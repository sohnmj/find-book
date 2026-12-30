---
description: 기능을 step으로 나눠 계획하고, step마다 새 Claude 세션에서 실행한다
argument-hint: "[만들 기능]"
---

만들 기능: $ARGUMENTS

아래 순서로 진행한다. 3번의 승인을 받기 전에는 `phases/`에 파일을 만들지 않는다.

## 1. 파악
`CLAUDE.md`, `docs/`, 관련 코드를 읽는다. 문서에 `{...}` 자리표시자가 남아 있으면 이번 기능에 필요한 항목만 사용자에게 물어 채운다.

## 2. 논의
결과가 크게 달라지는 결정만 사용자에게 묻는다. 나머지는 가정을 밝히고 넘어간다.

## 3. step 설계와 승인
step 목록을 보여주고 승인을 받는다. step마다 이름, 할 일, 검증 명령을 적는다.

- step 하나는 모듈이나 레이어 하나만 다루고, 끝났을 때 검증 명령이 통과하는 상태여야 한다.
- 테스트와 구현은 같은 step에 둔다. 나누면 테스트만 있는 step이 검증을 통과하지 못한다.

## 4. 파일 생성
`phases/<phase>/index.json` (phase 이름 예: `0-mvp`)

```json
{
  "steps": [
    { "name": "core-types", "status": "pending", "verify": ["python -m pytest -q tests/test_core.py"] },
    { "name": "split-parser", "status": "pending", "verify": ["python -m pytest -q tests"] }
  ]
}
```

- `verify`는 저장소 루트에서 하나씩 실행되고, 모두 종료 코드 0이어야 step이 완료된다. Windows에서는 cmd로 실행되므로 셸 전용 문법을 피한다. 빌드와 린트가 있으면 함께 넣는다.
- 파일을 만든 뒤에는 `index.json`을 고치지 않는다. `summary`, `error`, 상태는 실행기가 기록한다.

`phases/<phase>/step<N>.md` (N은 0부터, `steps` 순서와 같다)

```markdown
## 먼저 읽을 파일
- {경로}: {읽는 이유}

## 작업
{만들 파일과 공개 함수·클래스의 시그니처, 지켜야 할 규칙과 그 이유}

## 테스트할 동작
- {입력과 기대 결과. 경계값과 실패 경우 포함}

## 하지 않을 것
- {X. 이유: Y}
```

step을 실행하는 세션은 이 대화를 볼 수 없다. 논의에서 정한 내용 중 필요한 것은 모두 step 파일에 적는다. 내부 구현 방법까지 정해주지는 않는다.

## 5. 실행
`python scripts/execute.py <phase>`를 백그라운드로 실행한다. step 하나가 최대 30분 걸릴 수 있다. `--push`는 사용자가 요청할 때만 붙인다.

실행기는 `feat-<phase>` 브랜치를 만들고, step마다 새 세션 실행 → 검증 → 커밋을 한다. 실패하면 원인을 전달해 3번까지 시도한다.

| 종료 코드 | 할 일 |
|---|---|
| 0 | 결과를 요약하고 `/code-review`를 제안한다. |
| 1 | 출력과 `phases/<phase>/step<N>-output.json`을 읽고 원인을 찾아 보고한다. 지시가 잘못됐으면 사용자와 상의해 step 파일을 고친다. |
| 2 | 사용자에게 필요한 조치를 알린다. |

원인을 해결한 뒤 같은 명령을 다시 실행하면 멈춘 step부터 이어진다.
