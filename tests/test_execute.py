"""실행기를 임시 git 저장소에서 가짜 claude와 함께 실제 프로세스로 돌려 검증한다."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

EXECUTE = Path(__file__).parents[1] / "scripts" / "execute.py"
CHECK = f'"{sys.executable}" check.py'  # result.txt가 "좋음"이면 통과
FAKE_CLAUDE = '''
import json, pathlib, sys, time
here = pathlib.Path(__file__).parent
replies = json.loads((here / "replies.json").read_text("utf-8"))
reply = replies.pop(0)
(here / "replies.json").write_text(json.dumps(replies), "utf-8")
with open(here / "calls.jsonl", "a", encoding="utf-8") as log:
    log.write(json.dumps({"prompt": sys.stdin.buffer.read().decode("utf-8"), "args": sys.argv[1:]}) + "\\n")
if "result" in reply:
    pathlib.Path("result.txt").write_text(reply["result"], "utf-8")
time.sleep(reply.get("sleep", 0))
print(json.dumps({"structured_output": reply.get("output")}))
sys.exit(reply.get("exit", 0))
'''


def done(message="요약", **extra):
    return {"output": {"status": "completed", "message": message}, "result": "좋음", **extra}


class Repo:
    def __init__(self, tmp_path):
        self.root, self.fake = tmp_path / "repo", tmp_path / "fake"
        self.phase = self.root / "phases" / "0-mvp"
        for folder in (self.root / "scripts", self.fake, self.phase):
            folder.mkdir(parents=True)
        shutil.copy(EXECUTE, self.root / "scripts")
        (self.root / "check.py").write_text(
            "import pathlib, sys\np = pathlib.Path('result.txt')\n"
            "ok = p.exists() and p.read_text('utf-8') == '좋음'\n"
            "print('CHECK_OUTPUT')\nsys.exit(not ok)\n", "utf-8")
        (self.root / ".gitignore").write_text("phases/**/*-output.json\n", "utf-8")
        (self.fake / "claude.py").write_text(FAKE_CLAUDE, "utf-8")
        if os.name == "nt":
            (self.fake / "claude.cmd").write_text(f'@"{sys.executable}" "%~dp0claude.py" %*\n')
        else:
            script = self.fake / "claude"
            script.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$(dirname "$0")/claude.py" "$@"\n')
            script.chmod(0o755)
        (self.fake / "gitconfig").write_text("[user]\nname = t\nemail = t@example.com\n")
        self.env = {**os.environ, "PATH": f"{self.fake}{os.pathsep}{os.environ['PATH']}",
                    "GIT_CONFIG_GLOBAL": str(self.fake / "gitconfig"), "PYTHONUTF8": "1"}
        self.git("init", "-q", "-b", "main")
        self.git("add", ".")
        self.git("commit", "-qm", "init")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, env=self.env, capture_output=True,
                              encoding="utf-8", check=True).stdout.strip()

    def plan(self, *steps):
        steps = [{"name": f"s{i}", "status": "pending", "verify": [CHECK], **step}
                 for i, step in enumerate(steps)]
        (self.phase / "index.json").write_text(json.dumps({"steps": steps}), "utf-8")
        for i in range(len(steps)):
            (self.phase / f"step{i}.md").write_text(f"지시 {i}", "utf-8")

    def run(self, *replies, env=None):
        (self.fake / "replies.json").write_text(json.dumps(replies), "utf-8")
        return subprocess.run([sys.executable, "scripts/execute.py", "0-mvp"], cwd=self.root,
                              env={**self.env, **(env or {})}, capture_output=True, encoding="utf-8")

    @property
    def steps(self):
        return json.loads((self.phase / "index.json").read_text("utf-8"))["steps"]

    @property
    def calls(self):
        log = self.fake / "calls.jsonl"
        return [json.loads(line) for line in log.read_text("utf-8").splitlines()] if log.exists() else []


@pytest.fixture
def repo(tmp_path):
    return Repo(tmp_path)


def test_runs_steps_in_order_with_one_commit_each(repo):
    repo.plan({}, {})
    result = repo.run(done("첫 산출물"), done("둘째"))
    assert result.returncode == 0, result.stdout + result.stderr
    assert [s["status"] for s in repo.steps] == ["completed", "completed"]
    assert repo.steps[0]["summary"] == "첫 산출물"
    assert repo.git("branch", "--show-current") == "feat-0-mvp"
    assert repo.git("log", "--format=%s", "main..HEAD").splitlines() == [
        "feat(0-mvp): step 1 s1", "feat(0-mvp): step 0 s0"]
    assert repo.git("status", "--porcelain") == ""
    first, second = repo.calls
    assert "지시 0" in first["prompt"] and CHECK in first["prompt"]
    assert "첫 산출물" in second["prompt"] and "지시 1" in second["prompt"]
    assert first["args"][first["args"].index("--permission-mode") + 1] == "auto"


def test_does_not_trust_completed_until_verify_passes(repo):
    repo.plan({})
    result = repo.run(done(result="나쁨"), done())
    assert result.returncode == 0
    assert "CHECK_OUTPUT" in repo.calls[1]["prompt"]  # 실패 출력을 다음 시도에 전달


def test_stops_after_three_failures_and_resumes(repo):
    repo.plan({}, {})
    bad = done(result="나쁨")
    assert repo.run(bad, bad, bad).returncode == 1
    assert [s["status"] for s in repo.steps] == ["error", "pending"]
    assert repo.git("log", "--format=%s", "main..HEAD") == ""
    assert repo.run(done(), done()).returncode == 0  # 다시 실행하면 실패한 step부터
    assert "CHECK_OUTPUT" in repo.calls[3]["prompt"]
    assert "error" not in repo.steps[0]


def test_blocked_stops_immediately(repo):
    repo.plan({})
    result = repo.run({"output": {"status": "blocked", "message": "API 키 필요"}})
    assert result.returncode == 2
    assert "API 키 필요" in result.stdout
    assert repo.steps[0]["status"] == "blocked"


@pytest.mark.parametrize("failure", [{"exit": 1, "output": None}, {"output": None}])
def test_retries_when_claude_fails(repo, failure):
    repo.plan({})
    assert repo.run(failure, done()).returncode == 0
    assert len(repo.calls) == 2


def test_timeout_is_a_failed_attempt(repo):
    repo.plan({})
    result = repo.run({"sleep": 30}, done(), env={"HARNESS_STEP_TIMEOUT": "3"})
    assert result.returncode == 0, result.stdout + result.stderr
    assert "초과" in repo.calls[1]["prompt"]


def test_refuses_to_start_with_uncommitted_changes(repo):
    repo.plan({})
    (repo.root / "check.py").write_text("작업 중", "utf-8")
    result = repo.run(done())
    assert result.returncode == 1 and "check.py" in result.stdout
    assert repo.calls == [] and repo.git("branch", "--show-current") == "main"


@pytest.mark.parametrize("broken", ["verify", "step file"])
def test_invalid_plan_fails_before_calling_claude(repo, broken):
    repo.plan({}, {"verify": []} if broken == "verify" else {})
    if broken == "step file":
        (repo.phase / "step1.md").unlink()
    result = repo.run(done(), done())
    assert result.returncode == 1 and "step 1" in result.stdout
    assert repo.calls == []
