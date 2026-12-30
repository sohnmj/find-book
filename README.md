# AI가 추천한 책, 우리 동네 도서관에서

AI들이 추천한 책 중에서 **내가 다니는 도서관에서 빌릴 수 있는 책**을 찾아 주는 웹 서비스입니다.

**사이트: https://find-book-c5rd.onrender.com**

주말에 동네 도서관에 가려는데 뭘 빌릴지 못 정한 직장인이 금요일 밤 휴대폰으로 여는 서비스입니다. "푹 빠져 읽고 싶어요" 같은 상황과 자주 가는 도서관을 고르면, AI 2곳 이상이 추천한 책을 도서관별 대출 상태와 함께 보여 줍니다. GenRank.com 개발·영상 공모전 2027 개발 트랙 출품작입니다.

## 할 수 있는 일
- 상황을 고르면 연결된 GenRank 질문의 추천 도서가 나옵니다. AI에게 실제로 한 질문과 GenRank 원문 링크를 함께 보여 줍니다.
- 전국 도서관에서 최대 3곳을 골라 책마다 대출 가능 / 대출 중 / 소장 안 함 / 확인 못 함을 봅니다. 상태는 어제 기준입니다.
- 빌릴 수 있는 책이 먼저 나옵니다. "읽었어요"를 누른 책은 빠지고, 분류가 비슷한 책이 위로 올라옵니다.
- 큰 도서관 3곳에서 추천 도서가 얼마나 대출 중인지 견준 "이번 주 발견"을 근거와 함께 보여 줍니다.
- 상황과 질문마다 주소가 따로 있어 그대로 공유할 수 있습니다.
- 빌릴 수 있는 책이 없으면 같은 분야의 다른 추천 도서를 찾아 줍니다.

로그인은 없습니다. 고른 도서관과 읽은 책은 브라우저에만 저장합니다.

## 쓴 데이터

| 출처 | API 경로 | 쓰임 |
|---|---|---|
| [GenRank.com](https://www.genrank.com) | `GET /api/v2/questions/results` | 도서 질문별 AI 답변과 답에 나온 이름 |
| [도서관 정보나루](https://www.data4library.kr) | `/api/srchBooks` | 책 이름을 ISBN, 저자, 분류번호와 연결 |
| | `/api/libSrch` | 전국 도서관 목록 |
| | `/api/bookExist` | 도서관별 소장과 대출 가능 여부. 큰 도서관 3곳은 하루 한 번 미리 조회 |

GenRank 답변은 저장해 두고 쓰며, 매주 새 측정이 나오면 다시 받아 페이지를 새로 만듭니다. 화면을 열 때는 GenRank를 부르지 않습니다.

## 만드는 과정
1. GenRank 답변에서 AI 2곳 이상이 말한 이름을 모읍니다.
2. 도서관 정보나루에서 제목과 저자가 맞는 책을 찾아 ISBN과 연결합니다.
3. 자동으로 확정하지 못한 이름은 사람이 확인해 `data/review.csv`에 적습니다. 엉뚱한 책을 보여 주지 않기 위해서입니다.
4. 화면에서 고른 도서관의 대출 상태를 조회하고 하루 동안 저장합니다.

## 실행 방법
Python 3.14, Node.js 24, Docker가 필요합니다(이 버전에서 확인했습니다). API 키는 GenRank와 도서관 정보나루에서 각각 받습니다.

저장소 맨 위에 `.env` 파일을 만듭니다. 이 파일은 Git에 올라가지 않습니다.
```
GENRANK_API_KEY=
DATA4LIBRARY_API_KEY=
```

준비합니다.
```bash
pip install -r backend/requirements.txt
npm --prefix frontend install
docker compose up -d --wait db
python -m backend.app.jobs.collect_libraries   # 도서관 목록
python -m backend.app.jobs.collect_books       # 이번 주 추천 도서
```

API와 화면을 터미널 두 개에서 각각 켭니다.
```bash
python -m uvicorn backend.app.api.main:app     # http://127.0.0.1:8000
npm --prefix frontend run dev                  # http://localhost:5173
```

도서관 정보나루는 하루 500건 이상 호출하려면 IP를 등록해야 합니다. 등록하지 않은 컴퓨터에서 한도를 넘기면 대출 상태가 "확인 못 함"으로 나옵니다.

테스트는 DB를 켠 상태에서 실행합니다.
```bash
pip install pytest==9.0.3
python -m pytest -q tests
```

## 구조
FastAPI, PostgreSQL, React로 만들었습니다. 화면은 Render, API와 DB와 정기 수집은 별도 서버에서 Docker로 돌립니다.

- [기능과 범위](docs/PRD.md)
- [아키텍처와 배포](docs/ARCHITECTURE.md)
- [기술 결정과 이유](docs/ADR.md)
- [화면 디자인](docs/DESIGN.md)
- [GenRank에 물어볼 수 있는 도서 질문](docs/range.md)
