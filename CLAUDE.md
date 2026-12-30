# 프로젝트: AI가 추천한 책, 우리 동네 도서관에서

AI들이 추천한 책(GenRank)을 사용자가 고른 도서관의 대출 상태(도서관 정보나루)와 연결하는 웹 서비스다. GenRank.com 개발·영상 공모전 2027 개발 트랙 출품작이다.

## 명령어
- 테스트: `python -m pytest -q tests`, 화면은 `npm --prefix frontend test`
- 하네스 실행: `python scripts/execute.py <phase>`
- 개발용 DB: `docker compose up -d --wait db` (DB를 쓰는 테스트에도 필요하다)
- API: `python -m uvicorn backend.app.api.main:app`
- 화면: `npm --prefix frontend run dev`, 빌드는 `npm --prefix frontend run build`

## 문서
**현재 아키텍처는 `docs/ARCHITECTURE.md`를 참조한다.** 구조, API, DB, 배포를 바꾸면 이 문서도 함께 고친다. 나머지는 필요할 때만 읽는다.
- `docs/PRD.md`: 목표와 범위. 기능을 넣을지 판단할 때
- `docs/ARCHITECTURE.md`: 폴더 구조, 데이터 흐름, API, DB, 배포. 새 파일을 만들거나 모듈을 연결하거나 배포할 때
- `docs/ADR.md`: 기술 선택과 이유. 의존성을 추가하거나 바꿀 때
- `docs/DESIGN.md`: 화면 흐름, 상태, 디자인에서 지킬 것. 화면을 바꿀 때
- `docs/range.md`: GenRank에 물어볼 수 있는 도서 질문과 호출 한도. 질문이나 수집을 바꿀 때
- `GLOSSARY.md`: 용어. 이름을 짓거나 화면 문구를 쓸 때

## 테스트
구현과 버그 수정은 `tdd` 스킬을 따른다. 작업을 끝낼 때 `.claude/hooks/tdd_gaurd.py`가 수정한 파일의 테스트를 실행하고, 실패하면 종료를 막는다.
- 훅이 테스트를 찾을 수 있게 이름을 맞춘다: `calc.py` → `test_calc.py`, `calc.ts` → `calc.test.ts`, `Calc.java` → `CalcTest.java`

## 서브에이전트
- 인터넷 검색과 자료 조사는 직접 하지 않고 `research` 서브에이전트에 맡긴다. 검색 결과가 메인 대화를 채우지 않게 하기 위해서다.

## 규칙
- 외부 API는 `backend/app/clients/`에서만 호출한다. 키가 화면이나 로그에 나가지 않게 하기 위해서다.
- API 키와 서버 IP는 저장소에 적지 않는다. 공개 저장소이기 때문이다.
- 조회 실패를 "소장 안 함"으로 표시하지 않는다. "확인 못 함"과 뜻이 다르기 때문이다.
- AI 수를 코드나 문구에 고정하지 않는다. GenRank가 측정하는 AI가 바뀌기 때문이다.
- 커밋 메시지는 `feat:`, `fix:`, `refactor:`, `docs:`로 시작한다.
