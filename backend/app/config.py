"""API 키. 저장소 맨 위의 .env에서 읽는다."""
from pathlib import Path

ROOT = Path(__file__).parents[2]


def read_env():
    lines = (ROOT / ".env").read_text("utf-8-sig").splitlines()
    return dict(line.strip().split("=", 1) for line in lines if "=" in line)
