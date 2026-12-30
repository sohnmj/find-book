"""tdd_gaurd 훅을 실제 훅처럼 별도 프로세스로 실행해 검증한다."""
import json
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

GUARD = Path(__file__).parents[1] / ".claude" / "hooks" / "tdd_gaurd.py"
RED_TEST = "from calc import add\n\ndef test_add():\n    assert add(1, 2) == 3\n"
GOOD = "def add(a, b):\n    return a + b\n"
BAD = "def add(a, b):\n    return 0  # wrong\n"
needs_npm = pytest.mark.skipif(not shutil.which("npm"), reason="npm 없음")
windows_only = pytest.mark.skipif(sys.platform != "win32", reason="가짜 .bat 래퍼 사용")


class Project:
    def __init__(self, root):
        self.root = root
        self.session = uuid.uuid4().hex

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def hook(self, event, **data):
        payload = {"hook_event_name": event, "session_id": self.session,
                   "cwd": str(self.root), **data}
        env = {**os.environ, "CLAUDE_PROJECT_DIR": str(self.root)}
        done = subprocess.run([sys.executable, str(GUARD)], env=env, capture_output=True,
                              input=json.dumps(payload).encode())
        assert done.returncode == 0, done.stderr.decode("utf-8", "replace")
        return json.loads(done.stdout) if done.stdout.strip() else {}

    def edit(self, name):
        assert self.hook("PreToolUse", tool_name="Edit",
                         tool_input={"file_path": str(self.root / name)}) == {}

    def shell(self, command):
        assert self.hook("PreToolUse", tool_name="Bash", tool_input={"command": command}) == {}

    def stop(self, active=False):
        return self.hook("Stop", stop_hook_active=active)


@pytest.fixture
def project(tmp_path):
    return Project(tmp_path)


# ---------- 검사 대상 ----------

@pytest.mark.parametrize("name", [
    "README.md", "config.json", "pkg/__init__.py", "conftest.py", "vite.config.ts",
    "types.d.ts", "test_calc.py", "calc_test.py", "a.test.ts", "a.spec.jsx",
    "src/test/java/FooTest.java", "tests/helper.py", "node_modules/x/index.js",
    ".claude/hooks/x.py", "src/app/page.tsx", "src/app/layout.ts", "src/app/loading.tsx",
    "src/app/error.tsx", "src/app/not-found.tsx", "src/types.ts", "src/types/user.ts",
])
def test_ignores_excluded_files(project, name):
    project.write(name, "")
    project.edit(name)
    assert project.stop() == {}


@pytest.mark.parametrize("name", ["calc.py", "src/a.tsx", "a.mjs", "Foo.java", "latest.js",
                                  "src/homepage.tsx", "src/error.ts", "types/a.py"])
def test_reports_source_files_without_tests(project, name):
    project.write(name, "")
    project.edit(name)
    result = project.stop()
    assert name in result["systemMessage"] and "decision" not in result
    assert project.stop() == {}  # 같은 파일을 반복해서 알리지 않는다


def test_ignores_files_outside_project(project):
    project.write("../outside.py", "")
    project.edit("../outside.py")
    assert project.stop() == {}


def test_ignores_deleted_files(project):
    project.edit("calc.py")
    assert project.stop() == {}


def test_uses_nearest_test_for_same_file_name(project):
    project.write("a/test_calc.py", "def test_a():\n    assert True\n")
    project.write("b/test_calc.py", "def test_b():\n    assert False\n")
    project.write("a/calc.py", "")
    project.edit("a/calc.py")
    assert project.stop() == {}


# ---------- 셸로 쓴 파일 ----------

@pytest.mark.parametrize("command", [
    "cat > calc.py <<'EOF'\nx\nEOF", "echo x >> 'calc.py'", "echo x | tee -a calc.py",
    "sed -i 's/a/b/' calc.py", "sed -i 's/a$/b/' calc.py", "Set-Content -Path calc.py -Value x", "'x' | Out-File calc.py",
])
def test_tracks_shell_writes(project, command):
    project.write("calc.py", "")
    project.shell(command)
    assert "calc.py" in project.stop()["systemMessage"]


@pytest.mark.parametrize("command", [
    'cat > "$S/calc.py"', "sed -i 's/a/b/' ${DIR}/calc.py", "'x' | Out-File $env:TEMP/calc.py",
    "sed -i 's/f(\"a.py\")/f(\"calc.py\")/' README.md",
    "sed -i 's/a/b/' README.md && python calc.py", "sed 's/a/b/' calc.py; ls -i",
    "python calc.py > out.txt 2>&1","cat calc.py", "sed -n 1,5p calc.py", "echo 'x => calc.py'",
])
def test_allows_shell_commands_that_do_not_write_code(project, command):
    project.write("calc.py", "")
    project.shell(command)
    assert project.stop() == {}


# ---------- 종료 전 Green 확인 ----------

def start_edit(project):
    project.write("tests/test_calc.py", RED_TEST)
    project.write("calc.py", BAD)
    project.edit("calc.py")


def test_stop_blocks_until_green(project):
    start_edit(project)
    result = project.stop()
    assert result["decision"] == "block" and "assert 0 == 3" in result["reason"]
    project.write("calc.py", GOOD)
    assert project.stop(active=True) == {}


def test_stop_ignores_session_without_code_edits(project):
    project.write("tests/test_calc.py", RED_TEST)
    assert project.stop() == {}


def test_stop_gives_up_with_warning_after_three_blocks(project):
    start_edit(project)
    assert project.stop()["decision"] == "block"
    assert project.stop(active=True)["decision"] == "block"
    assert project.stop(active=True)["decision"] == "block"
    last = project.stop(active=True)
    assert "decision" not in last and "systemMessage" in last
    assert project.stop()["decision"] == "block"  # 다음 턴에는 다시 강제


def test_stop_blocks_when_test_file_has_no_tests(project):
    start_edit(project)
    project.write("tests/test_calc.py", "x = 1\n")
    assert project.stop()["decision"] == "block"


# ---------- JS/TS ----------

JS_TEST = ("import test from 'node:test';\nimport assert from 'node:assert';\n"
           "import { add } from '../src/calc.EXT';\n"
           "test('add', () => assert.equal(add(1, 2), 3));\n")


@needs_npm
@pytest.mark.parametrize("ext", ["js", "ts"])
def test_js_red_and_green(project, ext):
    project.write("package.json", '{"type": "module", "scripts": {"test": "node --test"}}')
    project.write(f"tests/calc.test.{ext}", JS_TEST.replace("EXT", ext))
    project.write(f"src/calc.{ext}", "export const add = (a, b) => 0;\n")
    project.edit(f"src/calc.{ext}")
    assert project.stop()["decision"] == "block"
    project.write(f"src/calc.{ext}", "export const add = (a, b) => a + b;\n")
    assert project.stop() == {}


@needs_npm
@pytest.mark.parametrize("script", [
    'echo \\"Error: no test specified\\" && exit 1', "no-such-runner-xyz",
])
def test_js_without_working_runner_blocks(project, script):
    project.write("package.json", '{"scripts": {"test": "%s"}}' % script)
    project.write("calc.test.js", "x")
    project.write("calc.js", "")
    project.edit("calc.js")
    assert project.stop()["decision"] == "block"


# ---------- Java (가짜 래퍼로 명령과 판정만 확인) ----------

@windows_only
@pytest.mark.parametrize("build, wrapper, expected_arg", [
    ("build.gradle", "gradlew.bat", "--tests CalcTest"),
    ("pom.xml", "mvnw.cmd", "-Dtest=CalcTest"),
])
def test_java_commands(project, build, wrapper, expected_arg):
    project.write(build, "")
    project.write("src/test/java/CalcTest.java", "")
    project.write("src/main/java/Calc.java", "")
    project.edit("src/main/java/Calc.java")
    project.write(wrapper, "@echo %*> args.txt\n@exit /b 1\n")
    assert project.stop()["decision"] == "block"
    assert expected_arg in (project.root / "args.txt").read_text()
    project.write(wrapper, "@exit /b 0\n")
    assert project.stop() == {}
