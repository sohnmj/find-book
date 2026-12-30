"""Claude Code 훅: 작업을 끝낼 때 수정한 코드의 테스트가 통과하는지 확인한다.

PreToolUse  수정하는 구현 파일을 기록만 한다. 막지 않는다.
Stop        기록한 파일의 테스트가 통과할 때까지 종료를 막고, 테스트가 없는 파일은 사용자에게 알린다.
"""
import json
import locale
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

JS_EXTS = (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".mts", ".cts")
CODE_EXTS = (".py", ".java") + JS_EXTS
# 테스트를 확인하지 않는 파일과 폴더. 이름이 .으로 시작하는 폴더도 제외한다.
EXCLUDED_FILES = re.compile(
    r"^(__init__|conftest|setup)\.py$|\.config\.[cm]?[jt]s$|\.d\.[cm]?ts$"
    r"|^(package|module)-info\.java$"
    r"|^(layout|page)\.tsx?$|^(loading|error|not-found)\.tsx$|^types\.ts$"  # Next.js, 타입
)
EXCLUDED_DIRS = {"node_modules", "venv", "build", "dist", "target", "out", "coverage"}
TEST_DIRS = {"test", "tests", "__tests__"}
TEST_FILES = re.compile(r"^test_.*\.py$|_test\.py$|\.(test|spec)\.[cm]?[jt]sx?$|Tests?\.java$")

TEST_TIMEOUT = 240  # settings.json의 훅 timeout보다 짧아야 한다
MAX_STOP_BLOCKS = 3

SHELL_WRITES = re.compile(
    r"""(?:(?<![-=])>>?|\btee\s+(?:-a\s+)?
        |\b(?:Set-Content|Add-Content|Out-File)\s+(?:-(?:Literal|File)?Path\s+)?)
        \s*["']?([^\s"';|&<>]+)""",
    re.VERBOSE | re.IGNORECASE,
)
SHELL_WORD = r"""(?:"[^"]*"|'[^']*'|[^\s;|&"'])+"""
SED_COMMAND = re.compile(rf"\bsed((?:[ \t]+{SHELL_WORD})+)")
SED_IN_PLACE = re.compile(r"-[a-zA-Z]*i|--in-place")


# ---------- 대상 파일과 대응 테스트 ----------

def is_guarded(path, root):
    if not path.is_relative_to(root) or path.suffix not in CODE_EXTS:
        return False
    if EXCLUDED_FILES.search(path.name) or TEST_FILES.search(path.name):
        return False
    folders = path.relative_to(root).parts[:-1]
    if "types" in folders and path.suffix in JS_EXTS:
        return False
    return not any(f.startswith(".") or f in EXCLUDED_DIRS | TEST_DIRS for f in folders)


def test_names(path):
    if path.suffix == ".py":
        return [f"test_{path.stem}.py", f"{path.stem}_test.py"]
    if path.suffix == ".java":
        return [f"{path.stem}Test.java", f"{path.stem}Tests.java"]
    return [f"{path.stem}.{kind}{ext}" for kind in ("test", "spec") for ext in JS_EXTS]


def find_tests(path, root):
    """이름이 맞는 테스트 중 경로가 구현 파일과 가장 비슷한 것을 고른다."""
    names, found = set(test_names(path)), []
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in EXCLUDED_DIRS]
        found += [Path(folder, name) for name in files if name in names]
    if not found:
        return []
    score = {test: len(set(test.parts) & set(path.parts)) for test in found}
    return [test for test in found if score[test] == max(score.values())]


# ---------- 테스트 실행 ----------

def find_up(start, root, *names):
    for folder in (start, *start.parents):
        for name in names:
            if (folder / name).exists():
                return folder / name
        if folder == root:
            return None


def test_command(test, root):
    """(명령, 실행 폴더)를 돌려준다. 실행할 방법이 없으면 이유를 담아 RuntimeError."""
    if test.suffix == ".py":
        python = find_up(root, root, ".venv/Scripts/python.exe", ".venv/bin/python",
                         "venv/Scripts/python.exe", "venv/bin/python")
        return [str(python or sys.executable), "-m", "pytest", "-q", str(test)], root

    if test.suffix == ".java":
        build = find_up(test.parent, root, "pom.xml", "build.gradle", "build.gradle.kts")
        if not build:
            raise RuntimeError("pom.xml이나 build.gradle이 없습니다.")
        maven = build.name == "pom.xml"
        wrapper, tool = ("mvnw", "mvn") if maven else ("gradlew", "gradle")
        if os.name == "nt":
            wrapper += ".cmd" if maven else ".bat"
        runner = find_up(build.parent, root, wrapper) or shutil.which(tool)
        if not runner:
            raise RuntimeError(f"{wrapper}나 {tool}을 찾을 수 없습니다.")
        target = [f"-Dtest={test.stem}"] if maven else ["--tests", test.stem]
        return [str(runner), "test", *target], build.parent

    package = find_up(test.parent, root, "package.json")
    npm = shutil.which("npm")
    if not package or not npm:
        raise RuntimeError("package.json이나 npm이 없습니다.")
    script = json.loads(package.read_text("utf-8")).get("scripts", {}).get("test", "")
    if not script or "no test specified" in script:
        raise RuntimeError("package.json에 scripts.test가 없습니다.")
    return [npm, "test", "--", test.relative_to(package.parent).as_posix()], package.parent


def decode(raw):
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode(locale.getencoding(), "replace")


def run_test(test, root):
    """(통과 여부, 출력)"""
    try:
        command, cwd = test_command(test, root)
    except RuntimeError as error:
        return False, str(error)
    # 파이프를 쓰면 시간 초과 때 손자 프로세스가 붙잡고 있어 멈출 수 있으므로 파일로 받는다.
    with tempfile.TemporaryFile() as log:
        process = subprocess.Popen(command, cwd=cwd, stdin=subprocess.DEVNULL, stdout=log,
                                   stderr=subprocess.STDOUT, env={**os.environ, "CI": "true"})
        try:
            code = process.wait(TEST_TIMEOUT)
        except subprocess.TimeoutExpired:
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)],
                               capture_output=True)
            process.kill()
            return False, f"테스트가 {TEST_TIMEOUT}초 안에 끝나지 않았습니다."
        log.seek(0)
        output = decode(log.read())[-2000:].strip()
    return code == 0, output


# ---------- 세션 상태 ----------

def state_file(session):
    return Path(tempfile.gettempdir(), "tdd_gaurd", f"{session}.json")


def load_state(session):
    try:
        return json.loads(state_file(session).read_text("utf-8"))
    except FileNotFoundError:
        return {"edited": [], "stop_blocks": 0}


def save_state(session, state):
    state_file(session).parent.mkdir(exist_ok=True)
    state_file(session).write_text(json.dumps(state), "utf-8")


# ---------- 훅 ----------

def shell_targets(command):
    targets = SHELL_WRITES.findall(command)
    for arguments in SED_COMMAND.findall(command):
        words = re.findall(SHELL_WORD, arguments)
        if any(SED_IN_PLACE.match(word) for word in words):
            targets += [word.strip("\"'") for word in words]
    # 변수가 든 경로는 실제 위치를 알 수 없으므로 기록하지 않는다.
    targets = [target for target in targets if "$" not in target]
    # Git Bash 경로(/c/...)를 Windows 경로로 바꾼다.
    return [re.sub(r"^/([a-zA-Z])/", r"\1:/", t) if os.name == "nt" else t for t in targets]


def pre_tool_use(data, root):
    tool_input = data["tool_input"]
    if "command" in tool_input:
        targets = shell_targets(tool_input["command"])
    else:
        targets = [tool_input["file_path"]]
    paths = {Path(data["cwd"], target).resolve() for target in targets}
    paths = [path for path in paths if is_guarded(path, root)]
    if not paths:
        return None
    state = load_state(data["session_id"])
    state["edited"] = sorted({*state["edited"], *map(str, paths)})
    save_state(data["session_id"], state)
    return None


def stop(data, root):
    state = load_state(data["session_id"])
    if not state["edited"]:
        return None
    if not data.get("stop_hook_active"):
        state["stop_blocks"] = 0
    tests, untested, failures = set(), [], []
    for path in map(Path, state["edited"]):
        if path.exists():
            found = find_tests(path, root)
            tests.update(found)
            if not found:
                untested.append(path.relative_to(root).as_posix())
    for test in sorted(tests):
        passed, output = run_test(test, root)
        if not passed:
            failures.append(f"{test.relative_to(root).as_posix()}\n{output}")
    if not failures:
        state["edited"], state["stop_blocks"] = [], 0
        save_state(data["session_id"], state)
        if untested:
            return {"systemMessage": f"[TDD] 테스트가 없는 파일을 수정했습니다: {', '.join(untested)}"}
        return None
    state["stop_blocks"] += 1
    save_state(data["session_id"], state)
    if state["stop_blocks"] > MAX_STOP_BLOCKS:
        return {"systemMessage": "[TDD] 테스트가 아직 통과하지 않은 상태로 종료합니다."}
    return {"decision": "block",
            "reason": "[TDD] 테스트가 통과하지 않았습니다. 테스트를 약화하지 말고 "
                      "구현을 고치세요.\n\n" + "\n\n".join(failures)}


HANDLERS = {"PreToolUse": pre_tool_use, "Stop": stop}


def main():
    data = json.loads(sys.stdin.buffer.read())
    root = Path(os.environ["CLAUDE_PROJECT_DIR"]).resolve()
    result = HANDLERS[data["hook_event_name"]](data, root)
    if result:
        print(json.dumps(result))


if __name__ == "__main__":
    main()
