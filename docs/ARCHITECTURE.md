# 아키텍처

FastAPI, PostgreSQL, React + Vite. 화면은 Render, 나머지는 오라클 서버에 Docker로 배포한다.

## 폴더 구조
```
backend/app/clients/    # GenRank, 정보나루 API 호출
backend/app/books/      # 이름 정리, ISBN 연결, 검수 결과 적용
backend/app/libraries/  # 도서관 목록과 지역
backend/app/loans/      # 대출 상태 조회와 하루 캐시
backend/app/ranking/    # 읽은 책 제외, 취향 점수, 정렬
backend/app/api/        # 화면이 부르는 HTTP API
backend/app/jobs/       # 정기 수집
frontend/               # React 화면
data/review.csv         # 검수 결과
data/cache/             # 받은 답과 검색 결과. Git에 올리지 않는다
```

## 데이터 흐름
1. 매주: GenRank 질문과 답변 → AI 2곳 이상이 말한 이름 → ISBN 연결 → `review.csv` 적용 → DB
2. 정기: 정보나루 도서관 목록 → DB
3. 화면 요청: 질문 + 내 도서관 → 추천 도서 → 오늘 저장된 대출 상태가 있으면 사용, 없으면 정보나루 조회 후 저장 → 정렬 → 응답

읽은 책과 내 도서관은 브라우저에만 저장한다. 요청할 때만 서버로 보내고 서버는 저장하지 않는다.

## 실행
Docker가 켜져 있어야 한다. DB를 쓰는 테스트도 같은 DB의 임시 스키마에서 돈다.
```
pip install -r backend/requirements.txt
docker compose up -d --wait db
python -m backend.app.jobs.collect_libraries   # 도서관 목록
python -m backend.app.jobs.collect_books       # 이번 주 추천 도서
python -m uvicorn backend.app.api.main:app     # API (8000번)
npm --prefix frontend install
npm --prefix frontend run dev                  # 화면 (5173번)
```

## 배포
다른 서비스가 함께 도는 서버다. 이 서비스는 `books`라는 Docker 묶음으로만 다루고 8100번 포트만 연다.

서버: 저장소를 받고 `.env`에 `GENRANK_API_KEY`, `DATA4LIBRARY_API_KEY`, `POSTGRES_PASSWORD`(영문과 숫자만)를 넣은 뒤 실행한다. 수집은 켤 때와 그 뒤 하루마다 돈다.
```
docker compose -f compose.server.yaml up -d --build
docker compose -f compose.server.yaml logs collect   # 수집 결과
```
Render: Static Site를 만들고 아래처럼 정한다. 서버 주소는 공개 저장소에 적지 않고 Render 화면에서만 넣는다.
- Root Directory `frontend`, Build Command `npm ci && npm run build`, Publish Directory `dist`
- Redirects/Rewrites에 Rewrite 추가: `/api/*` → `http://서버IP:8100/api/*`

검수표는 이미지에 들어 있다. 서버에서 새로 추가된 "확인 필요" 줄은 컨테이너를 다시 만들면 사라지므로, 검수는 저장소의 `data/review.csv`에서 하고 다시 배포한다.

## 모듈 경계
- 외부 API는 `clients/`에서만 호출한다. 키가 화면이나 로그에 나가지 않게 하고, 호출량을 한곳에서 세기 위해서다.
- `ranking/`은 외부 API와 DB를 부르지 않는다. 입력만으로 순서를 시험할 수 있어야 한다.
- 자동 연결은 제목이 같고 저자 근거가 있을 때만 확정한다. 긴 제목은 같은 제목의 저자가 한 명뿐이면 확정한다. 나머지는 검수로 보낸다.
- 여러 권짜리 책은 1권으로 연결한다. 만화, 어린이용 각색본은 판본에서 뺀다.

## 외부 API에서 확인한 것 (2026-12-30)
- GenRank: 키 하나에 분당 10회, 하루 100회, 월 1,000회다. 주 1회만 수집하고 분당 한도에 맞춰 천천히 요청한다. 질문 범위와 수집할 때 확인할 것은 `docs/range.md`에 있다.
- 정보나루 `bookExist`: 도서관 1곳, ISBN 1개씩 조회한다. 시험한 9건은 0.5초 이내였다.
- 정보나루: 하루 500건 이상 호출하려면 서버 IP를 등록해야 한다.
- 정보나루 `libSrch`: 한 번 호출로 전국 도서관 1,641곳을 모두 받는다.
- 정보나루 `srchBooks`: 제목이 다른 책도 섞여 나온다. 제목을 다시 비교해야 한다.
