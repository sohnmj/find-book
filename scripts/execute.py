"""phases/<phase>/의 step을 순서대로 새 Claude 세션에서 실행한다.

사용법: python scripts/execute.py <phase> [--push]
종료 코드: 0 전부 완료, 1 실패, 2 사용자 개입 필요(blocked)

index.json은 이 스크립트만 쓴다. Claude는 결과만 보고하고, 완료 여부는 step의 verify 명령으로
판정한다. 멈춘 phase는 원인을 해결한 뒤 같은 명령으로 다시 실행하면 그 step부터 이어진다.
"""
import argparse
import json
import locale
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_ATTEMPTS = 3
STEP_TIMEOUT = int(os.environ.get("HARNESS_STEP_TIMEOUT", 1800))  # 초
RESULT_SCHEMA = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["completed", "blocked"]},
        "message": {"type": "string"},
    },
    "required": ["status", "message"],
}


# ---------- 프로세스 ----------

def decode(raw):
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode(locale.getencoding(), "replace")


def run(command, stdin="", **options):
    """(종료 코드, stdout, stderr). 시간이 초과되면 종료 코드는 None."""
    # 출력을 파이프로 받으면 시간 초과 때 손자 프로세스가 붙잡고 있어 멈출 수 있으므로 파일로 받는다.
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        process = subprocess.Popen(command, cwd=ROOT, stdin=subprocess.PIPE, stdout=out, stderr=err,
                                   **options)
        try:
            process.communicate(stdin.encode("utf-8"), STEP_TIMEOUT)
            code = process.returncode
        except subprocess.TimeoutExpired:
            code = None
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
            process.kill()
            process.wait()
        out.seek(0)
        err.seek(0)
        return code, decode(out.read()), decode(err.read())


def git(*args):
    code, out, err = run(["git", *args])
    if code != 0:
        sys.exit(f"git {args[0]} 실패: {err.strip()}")
    return out.strip()


# ---------- 계획 ----------

def load_steps(folder):
    if not (folder / "index.json").exists():
        fail(f"{folder / 'index.json'} 파일이 없습니다.")
    steps = json.loads((folder / "index.json").read_text("utf-8"))["steps"]
    for number, step in enumerate(steps):
        if not step.get("verify"):
            fail(f"step {number}에 verify 명령이 없습니다.")
        if not (folder / f"step{number}.md").exists():
            fail(f"step {number}의 지시 파일 step{number}.md가 없습니다.")
    return steps


def save_steps(folder, steps):
    text = json.dumps({"steps": steps}, indent=2, ensure_ascii=False) + "\n"
    (folder / "index.json").write_text(text, "utf-8")


def fail(message):
    print(f"ERROR: {message}")
    sys.exit(1)


def prepare_branch(folder, branch):
    """step 커밋에 사용자의 작업이 섞이지 않도록, 깨끗한 상태에서만 시작한다."""
    resuming = git("branch", "--show-current") == branch and any(
        step["status"] not in ("pending", "completed") for step in load_steps(folder))
    if resuming:
        return
    plan = folder.relative_to(ROOT).as_posix()
    changes = git("status", "--porcelain", "--", ".", f":(exclude){plan}")
    if changes:
        fail(f"커밋하지 않은 변경이 있습니다. 커밋하거나 치운 뒤 다시 실행하세요.\n{changes}")
    exists = git("branch", "--list", branch)
    git("switch", branch) if exists else git("switch", "-c", branch)


# ---------- step 실행 ----------

def build_prompt(phase, steps, number, instructions):
    step = steps[number]
    finished = [f"- step {i} {s['name']}: {s['summary']}" for i, s in enumerate(steps[:number])]
    parts = [
        f"`{phase}` 단계의 step {number} ({step['name']})을 수행하라.",
        "## 규칙\n"
        "- 아래 지시에 있는 작업만 한다.\n"
        "- 커밋, 브랜치 변경, `phases/` 수정은 하지 않는다. 실행기가 처리한다.\n"
        "- 끝내기 전에 아래 검증 명령을 직접 실행해 통과시킨다. 실행기가 같은 명령으로 다시 확인한다.\n"
        "- 검증을 통과시키려고 테스트를 약화하거나 삭제하지 않는다.\n"
        "- 끝나면 status를 completed로, message에 다음 step이 알아야 할 것(만든 파일, 공개 인터페이스, "
        "결정)을 한두 문장으로 보고한다.\n"
        "- API 키나 외부 설정처럼 사용자만 해결할 수 있는 문제라면 바로 멈추고 status를 blocked로, "
        "message에 필요한 조치를 보고한다.",
        "## 검증 명령\n" + "\n".join(f"- `{command}`" for command in step["verify"]),
    ]
    if finished:
        parts.append("## 이전 step 결과\n" + "\n".join(finished))
    if step.get("error"):
        parts.append("## 이전 시도의 실패 원인\n작업 폴더에 이전 시도의 변경이 남아 있다. "
                     f"원인을 먼저 파악하고 고쳐라.\n\n{step['error']}")
    return "\n\n".join([*parts, "## 지시\n" + instructions])


def ask_claude(prompt, log):
    """(보고, 오류) 중 하나만 채워 돌려준다."""
    command = [shutil.which("claude") or "claude", "-p", "--permission-mode", "auto",
               "--output-format", "json", "--json-schema", json.dumps(RESULT_SCHEMA)]
    code, out, err = run(command, prompt)
    log.write_text(json.dumps({"exit": code, "stdout": out, "stderr": err}, ensure_ascii=False), "utf-8")
    if code is None:
        return None, f"Claude 세션이 제한 시간 {STEP_TIMEOUT}초를 초과했습니다."
    try:
        report = json.loads(out)["structured_output"]
    except (ValueError, KeyError, TypeError):
        report = None
    if code != 0 or not report:
        return None, f"Claude 세션이 결과를 보고하지 못했습니다 (종료 코드 {code}).\n{(err or out)[-2000:]}"
    return report, None


def verify(commands):
    """실패한 첫 명령의 오류를 돌려준다. 모두 통과하면 None."""
    for command in commands:
        code, out, err = run(command, shell=True)
        if code != 0:
            reason = "시간 초과" if code is None else f"종료 코드 {code}"
            return f"검증 실패: `{command}` ({reason})\n{(out + err)[-3000:]}"
    return None


def run_step(folder, steps, number):
    step, phase = steps[number], folder.name
    instructions = (folder / f"step{number}.md").read_text("utf-8")
    for attempt in range(1, MAX_ATTEMPTS + 1):
        print(f"[step {number}] {step['name']} 시도 {attempt}/{MAX_ATTEMPTS}", flush=True)
        step["status"] = "running"
        save_steps(folder, steps)
        report, error = ask_claude(build_prompt(phase, steps, number, instructions),
                                   folder / f"step{number}-output.json")
        if report and report["status"] == "blocked":
            step.update(status="blocked", error=report["message"])
            save_steps(folder, steps)
            print(f"[step {number}] 사용자 개입 필요: {report['message']}")
            sys.exit(2)
        error = error or verify(step["verify"])
        if not error:
            step.update(status="completed", summary=report["message"])
            step.pop("error", None)
            save_steps(folder, steps)
            git("add", "-A")
            git("commit", "-m", f"feat({phase}): step {number} {step['name']}")
            print(f"[step {number}] 완료: {step['summary']}", flush=True)
            return
        step.update(status="error", error=error)
        save_steps(folder, steps)
        print(f"[step {number}] 실패: {error}", flush=True)
    sys.exit(1)


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", help="phases/ 아래 폴더 이름 (예: 0-mvp)")
    parser.add_argument("--push", action="store_true", help="모두 끝나면 브랜치를 origin에 push")
    args = parser.parse_args()

    folder, branch = ROOT / "phases" / args.phase, f"feat-{args.phase}"
    prepare_branch(folder, branch)
    steps = load_steps(folder)
    for number, step in enumerate(steps):
        if step["status"] != "completed":
            run_step(folder, steps, number)
    if args.push:
        git("push", "-u", "origin", branch)
    print(f"{args.phase} 완료: step {len(steps)}개, 브랜치 {branch}")


if __name__ == "__main__":
    main()
