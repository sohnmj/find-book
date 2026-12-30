# 프로젝트: {프로젝트명}

{무엇을 만드는지 한두 문장}

## 명령어
- 테스트: `python -m pytest -q tests`
- 하네스 실행: `python scripts/execute.py <phase>`
- {빌드, 린트, 개발 서버 등}

## 문서
필요할 때만 읽는다.
- `docs/PRD.md`: 목표와 범위. 기능을 넣을지 판단할 때
- `docs/ARCHITECTURE.md`: 폴더 구조와 데이터 흐름. 새 파일을 만들거나 모듈을 연결할 때
- `docs/ADR.md`: 기술 선택과 이유. 의존성을 추가하거나 바꿀 때

## 테스트
구현과 버그 수정은 `tdd` 스킬을 따른다. 작업을 끝낼 때 `.claude/hooks/tdd_gaurd.py`가 수정한 파일의 테스트를 실행하고, 실패하면 종료를 막는다.
- 훅이 테스트를 찾을 수 있게 이름을 맞춘다: `calc.py` → `test_calc.py`, `calc.ts` → `calc.test.ts`, `Calc.java` → `CalcTest.java`

## 서브에이전트
- 인터넷 검색과 자료 조사는 직접 하지 않고 `research` 서브에이전트에 맡긴다. 검색 결과가 메인 대화를 채우지 않게 하기 위해서다.

## 규칙
- {꼭 지킬 규칙과 이유. 예: 외부 API는 services/에서만 호출한다. 키가 클라이언트에 노출되지 않게 하기 위해서다.}
- 커밋 메시지는 `feat:`, `fix:`, `refactor:`, `docs:`로 시작한다.
