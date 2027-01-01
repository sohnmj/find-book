# 아키텍처

FastAPI, PostgreSQL, React + Vite. 화면은 Render, 나머지는 오라클 서버에 Docker로 배포한다.

```
브라우저 ── HTTPS ──> Render 정적 사이트 (화면)
                        ├─ 빌드할 때 /api/situations를 받아 상황과 질문마다 HTML을 만든다
                        └─ /api/* Rewrite ── HTTP ──> 오라클 서버 :8100
                                                       ├─ api      FastAPI ──> 정보나루 (대출 상태)
                                                       ├─ db       PostgreSQL 17
                                                       └─ collect  하루마다 ──> GenRank, 정보나루, Render 다시 빌드
```

- 사이트: https://find-book-c5rd.onrender.com
- 저장소: https://github.com/sohnmj/find-book

## 폴더 구조
```
backend/app/clients/    # GenRank, 정보나루 API 호출
backend/app/books/      # 이름 정리, ISBN 연결, 검수 결과 적용
backend/app/libraries/  # 도서관 목록과 지역
backend/app/loans/      # 대출 상태 조회와 하루 캐시
backend/app/ranking/    # 읽은 책 제외, 취향 점수, 정렬
backend/app/api/        # 화면이 부르는 HTTP API
backend/app/jobs/       # 정기 수집
backend/app/situations.py  # 상황과 GenRank 질문 연결
backend/app/questions.py   # 수집할 GenRank 질문
backend/app/schema.sql     # DB 테이블
frontend/               # React 화면
frontend/scripts/       # 추천 도서 받기, 페이지별 HTML과 사이트맵 만들기
data/review.csv         # 검수 결과
data/cache/             # 받은 답과 검색 결과. Git에 올리지 않는다
tests/                  # 백엔드, 훅, 하네스 테스트
```

## 데이터 흐름
1. 추천 도서: GenRank 질문과 답변 → AI 2곳 이상이 말한 이름 → ISBN 연결 → `review.csv` 적용 → DB. 수집은 하루마다 돌지만 이번 주 답이 `data/cache/`에 있으면 GenRank를 다시 부르지 않는다
2. 도서관: 정보나루 도서관 목록 → DB
3. 도서관 견주기: 하루 한 번 큰 도서관 3곳(`loans/comparison.py`)에서 화면에 나오는 추천 도서를 모두 조회해 저장한다. 정보나루를 최대 1,500번쯤 부른다. 확인하지 못한 책이 5%를 넘으면 지난 결과를 둔다
4. 화면 만들기: 견주기가 끝나면 Render 배포 훅을 부른다 → 빌드가 `/api/situations`를 `frontend/src/data.json`에 저장 → `/`, `/shelf/`, `/s/상황/`, `/q/질문/`의 HTML, `sitemap.xml`, `robots.txt`. 추천 도서를 받지 못하면 빌드가 실패하고 이전 화면이 남는다
5. 화면 요청: 질문 + 내 도서관 → 추천 도서 → 오늘 저장된 대출 상태가 있으면 사용, 없으면 정보나루 조회 후 저장 → 정렬 → 응답

읽은 책, 내 도서관, 빌릴 책, 기다리는 책은 브라우저에만 저장한다. 기다리는 책은 홈을 열 때 그 책이 들어 있는 질문으로 `/api/recommendations`를 불러 확인한다. 읽은 책과 내 도서관은 요청할 때만 서버로 보내고 서버는 저장하지 않는다. 빌릴 책은 서버로 보내지 않는다.

## HTTP API

| 요청 | 하는 일 |
|---|---|
| `GET /api/situations` | 측정 주, 상황과 연결된 질문, 각각의 추천 도서. 이번 주 추천 도서가 있는 질문만 준다. 큰 도서관을 견준 결과(`comparison`, 아직 없으면 null)도 준다. 화면을 빌드할 때 쓴다 |
| `GET /api/regions` | 시·도별 시·군·구 |
| `GET /api/libraries?sido=&sigungu=` | 그 지역의 도서관 |
| `POST /api/recommendations` | 질문(1~10개), 도서관(1~3곳), 읽은 책 → `books`(정렬된 추천 도서)와 `alternatives`(빌릴 책이 없을 때 같은 분야의 책) |
| `GET /api/shelves/{도서관}?start=` | 우리 동네 AI 책장. 화면에 나오는 질문의 추천 도서를 20권씩 대출 상태와 함께 준다. 화면이 `total`까지 이어서 부른다 |

없는 질문이나 도서관을 보내면 422로 답한다. 질문이 둘 이상이면 15권만 조회한다. 책장은 도서관 한 곳에 정보나루를 최대 500번쯤 부르므로 하루에 새로 여는 도서관을 30곳으로 제한하고, 넘으면 429로 답한다(`MAX_SHELVES_A_DAY`). 이미 연 책장은 저장된 상태로 계속 보여 준다.

## DB

| 테이블 | 내용 |
|---|---|
| `books` | 이번 주 추천 도서. 판본 ISBN 최대 3개, 분류번호, 추천한 AI와 질문 |
| `questions` | 이번 주에 답을 받은 질문 |
| `libraries` | 전국 도서관 |
| `comparisons` | 날짜별로 큰 도서관 3곳에서 조회한 추천 도서의 대출 상태. 화면에는 가장 최근 것을 쓴다 |
| `shelves` | 오늘 AI 책장을 연 도서관. 하루 제한을 세는 데만 쓰고 다음 날 지운다 |
| `loan_checks` | 도서관과 ISBN별 마지막 조회 결과와 날짜. 오늘 것만 다시 쓰고, 실패한 조회는 저장하지 않는다 |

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

서버: 저장소를 받고 `.env`에 `GENRANK_API_KEY`, `DATA4LIBRARY_API_KEY`, `POSTGRES_PASSWORD`(영문과 숫자만), `RENDER_DEPLOY_HOOK`(Render의 Settings → Deploy Hook 주소. 비밀번호처럼 다룬다)을 넣은 뒤 실행한다. 수집은 켤 때와 그 뒤 하루마다 돈다.
```
docker compose -f compose.server.yaml up -d --build
docker compose -f compose.server.yaml logs collect   # 수집 결과
```
코드를 바꾼 뒤에는 서버에서 `git pull`을 하고 위 첫 명령을 다시 실행한다.

Render: Static Site를 만들고 아래처럼 정한다. 서버 주소는 공개 저장소에 적지 않고 Render 화면에서만 넣는다.
- Root Directory `frontend`, Build Command `npm ci && npm run build`, Publish Directory `dist`
- Redirects/Rewrites에 Rewrite 추가: `/api/*` → `http://서버IP:8100/api/*`. Redirect로 하면 브라우저가 HTTP 주소를 막아 화면이 API를 부르지 못하고 서버 IP도 드러난다

검수표는 이미지에 들어 있다. 서버에서 새로 추가된 "확인 필요" 줄은 컨테이너를 다시 만들면 사라지므로, 검수는 저장소의 `data/review.csv`에서 하고 다시 배포한다.

## 모듈 경계
- 외부 API는 `clients/`에서만 호출한다. 키가 화면이나 로그에 나가지 않게 하고, 호출량을 한곳에서 세기 위해서다.
- 화면은 `/api/situations`를 직접 부르지 않는다. 빌드할 때 받은 `data.json`을 쓴다. 이 응답의 형식을 바꾸면 서버를 먼저 배포한다.
- `ranking/`은 외부 API와 DB를 부르지 않는다. 입력만으로 순서를 시험할 수 있어야 한다.
- 자동 연결은 제목이 같고 저자 근거가 있을 때만 확정한다. 긴 제목은 같은 제목의 저자가 한 명뿐이면 확정한다. 나머지는 검수로 보낸다.
- 여러 권짜리 책은 1권으로 연결한다. 만화, 어린이용 각색본, 검증 숫자가 틀린 ISBN은 판본에서 뺀다.

## 외부 API에서 확인한 것 (2026-12-30)
- GenRank: 키 하나에 분당 10회, 하루 100회, 월 1,000회다. 주 1회만 수집하고 분당 한도에 맞춰 천천히 요청한다. 질문 범위와 수집할 때 확인할 것은 `docs/range.md`에 있다.
- 정보나루 `bookExist`: 도서관 1곳, ISBN 1개씩 조회한다. 시험한 9건은 0.5초 이내였다.
- 정보나루: 하루 500건 이상 호출하려면 서버 IP를 등록해야 한다.
- 정보나루 `libSrch`: 한 번 호출로 전국 도서관 1,641곳을 모두 받는다.
- 정보나루 `srchBooks`: 제목이 다른 책도 섞여 나온다. 제목을 다시 비교해야 한다.
