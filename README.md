# AI가 추천한 책, 우리 동네 도서관에서

AI들이 추천한 책 중에서 **내가 다니는 도서관에서 빌릴 수 있는 책**을 찾아 주는 웹 서비스입니다.

**사이트: https://find-book-c5rd.onrender.com**

주말에 동네 도서관에 가려는데 뭘 빌릴지 못 정한 직장인이 금요일 밤 휴대폰으로 여는 서비스입니다. "푹 빠져 읽고 싶어요" 같은 상황과 자주 가는 도서관을 고르면, AI 2곳 이상이 추천한 책을 도서관별 대출 상태와 함께 보여 줍니다. GenRank.com 개발·영상 공모전 2027 개발 트랙 출품작입니다.

## 휴대폰 화면

| 상황 고르기 | 이번 주 발견 | 내 도서관에서 찾은 결과 | 빌릴 책 쪽지 |
|---|---|---|---|
| <img src="docs/screens/home.png" width="200" alt="책장에 꽂힌 책 아홉 권에서 읽고 싶은 상황을 고르는 첫 화면"> | <img src="docs/screens/finding.png" width="200" alt="같은 AI 추천 책의 대출 중 비율을 도서관 세 곳의 책장 빈자리로 견준 화면"> | <img src="docs/screens/result.png" width="200" alt="고른 도서관 세 곳에서 빌릴 수 있는 권수와 책별 대출 상태를 보여 주는 화면"> | <img src="docs/screens/slip.png" width="200" alt="담은 책을 도서관별로 묶고 길 찾기와 홈페이지로 이어 주는 쪽지 화면"> |

금요일 밤 휴대폰으로 여는 서비스라 폭 390px에서 먼저 만들었습니다.
- **순서:** 책을 누르면 그 상황의 질문이 아래에 펼쳐집니다. 추천 책을 열면 책장이 한 줄로 눕고, 내 도서관, AI에게 한 질문, 빌릴 수 있는 책, 빌릴 책 쪽지가 차례로 이어집니다.
- **모양:** 도서관에 있는 것만 썼습니다. 상황은 책등, 책은 청구기호 라벨, 대출 중인 비율은 책장의 빈자리, 추천한 AI 수는 선반에 꽂힌 책의 수입니다.
- **글자와 여백:** 글자는 여섯 단계, 간격은 8px 단위로 맞췄습니다. 버튼과 목록은 40px 이상이라 엄지로 누르기 쉽습니다.

**화면 폭에 따라** 같은 내용을 다르게 놓습니다. 휴대폰에서는 첫 책의 대출 상태까지 첫 화면에 들어오고, 넓은 화면에서는 고르는 곳과 결과를 나란히 봅니다.

<img src="docs/screens/situation.png" width="200" alt="휴대폰 화면. 고른 상황, 내 도서관, 한 줄로 미는 질문, 빌릴 수 있는 첫 책이 차례로 보인다"> <img src="docs/screens/wide.png" width="600" alt="넓은 화면. 왼쪽에 내 도서관과 질문, 오른쪽에 빌릴 수 있는 책 목록이 나란히 있다">

| 폭 | 상황 책장 | AI에게 한 질문 | 결과 |
|---|---|---|---|
| 휴대폰 (720px 미만) | 눕힌 책을 옆으로 밀거나 "모두 보기"로 펼치기 | 한 줄로 옆으로 밀기 | 질문 아래에 이어짐 |
| 태블릿 (720px부터) | 여러 줄로 모두 보임 | 여러 줄로 모두 보임 | 질문 아래에 이어짐 |
| 넓은 화면 (1120px부터) | 여러 줄로 모두 보임 | 왼쪽 칸 목록. 스크롤해도 따라옴 | 오른쪽 칸 |

**우리 동네 AI 책장**은 도서관 한 곳의 AI 추천 책을 모두 꽂은 책장입니다. 빈자리가 대출 중인 책이고, 키가 큰 책일수록 많은 AI가 추천했습니다.

<img src="docs/screens/shelf.png" width="260" alt="마포중앙도서관이 소장한 AI 추천 책을 꽂은 책장. 대출 중인 책은 빈자리로 보인다">

**다시 올 때**는 기다리던 책부터 봅니다. 대출 중인 책에서 "돌아오면 볼래요"를 눌러 두면, 다음에 홈을 열 때 돌아왔는지 먼저 알려 줍니다.

<img src="docs/screens/waiting.png" width="200" alt="기다리던 책 중 돌아온 책과 아직 대출 중인 책을 책장 바로 아래에서 알려 주는 홈 화면">

자세한 기준은 [docs/DESIGN.md](docs/DESIGN.md)에 있습니다.

## 할 수 있는 일
- 상황을 고르면 연결된 GenRank 질문의 추천 도서가 나옵니다. AI에게 실제로 한 질문과 GenRank 원문 링크를 함께 보여 줍니다.
- 전국 도서관에서 최대 3곳을 골라 책마다 대출 가능 / 대출 중 / 소장 안 함 / 확인 못 함을 봅니다. 상태는 어제 기준입니다.
- 빌릴 수 있는 책이 먼저 나옵니다. "읽었어요"를 누른 책은 빠지고, 분류가 비슷한 책이 위로 올라옵니다.
- "빌리러 가기"를 누른 책을 도서관별 쪽지로 모아, 길 찾기와 도서관 홈페이지로 이어 주고 휴대폰으로 보낼 수 있습니다.
- 큰 도서관 3곳에서 추천 도서가 얼마나 대출 중인지 견준 "이번 주 발견"을 근거와 함께 보여 줍니다.
- **우리 동네 AI 책장:** 도서관 한 곳을 고르면 AI들이 추천한 책이 책장에 꽂히고, 대출 중인 책은 빈자리로 남습니다. 완성된 책장은 그림으로 공유합니다. ([예시 보기](https://find-book-c5rd.onrender.com/shelf/))
- 대출 중인 책을 담아 두면 다음에 왔을 때 돌아왔는지 첫 화면에서 알려 줍니다.
- 상황 9개와 질문 23개마다 주소가 따로 있어 그대로 공유할 수 있습니다.
- 빌릴 수 있는 책이 없으면 같은 분야의 다른 추천 도서를 찾아 줍니다.

로그인은 없습니다. 고른 도서관, 읽은 책, 빌릴 책은 브라우저에만 저장합니다.

## 페이지 주소
빌드할 때 페이지마다 HTML을 따로 만듭니다([pages.ts](frontend/src/pages.ts), [prerender.mjs](frontend/scripts/prerender.mjs)). 추천 도서가 첫 HTML에 들어 있고, 제목, 설명(meta description), 공유 그림(og:image)이 페이지마다 다릅니다. 전체 목록은 [sitemap.xml](https://find-book-c5rd.onrender.com/sitemap.xml)에 있습니다.

| 페이지 | 주소 예시 | 공유 그림 |
|---|---|---|
| 상황 | [/s/thriller/](https://find-book-c5rd.onrender.com/s/thriller/) "푹 빠져 읽고 싶어요" | [thriller.png](frontend/public/og/thriller.png) |
| 질문 | [/q/books-thriller-best-general-2/](https://find-book-c5rd.onrender.com/q/books-thriller-best-general-2/) "일본 추리소설 추천해 줘" | [books-thriller-best-general-2.png](frontend/public/og/books-thriller-best-general-2.png) |
| 우리 동네 AI 책장 | [/shelf/](https://find-book-c5rd.onrender.com/shelf/) | [shelf.png](frontend/public/og/shelf.png) |

## 기다림, 빈 결과, 오류

<img src="docs/screens/states.png" width="800" alt="휴대폰 화면 네 장. 대출 상태를 조회하는 중, 빌릴 수 있는 책이 없어 다른 책을 권하는 결과, 대출 상태를 확인하지 못한 결과, 추천 API 오류와 다시 시도 버튼">

왼쪽부터 조회하는 중, 빌릴 수 있는 책이 없을 때, 대출 상태를 확인하지 못했을 때, API 오류입니다. 서버 응답을 일부러 바꿔 찍었습니다.

| 상황 | 화면에서 알려 주는 것 |
|---|---|
| 대출 상태를 조회하는 중 | 움직이는 책 그림과 "AI 추천 책을 찾고 있어요", 처음에는 몇 초 걸린다는 안내 |
| 빌릴 수 있는 책이 없음 | "어제 기준으로 빌릴 수 있는 책을 찾지 못했어요"와 같은 분야에서 빌릴 수 있는 다른 책 |
| 일부 도서관을 조회하지 못함 | 그 도서관만 "확인 못 함". "소장 안 함"과 구분합니다 |
| 추천 API 오류 | 이유와 "다시 시도" 버튼. 추천 도서 목록은 그대로 보여 줍니다 |
| AI 책장을 채우는 중 | 추천 도서 중 몇 권을 확인했는지와 예상 시간 |
| 휴관일 수 있는 도서관 | 비율 대신 도서관에 확인하라는 안내 |

## 쓴 데이터

| 출처 | API 경로 | 쓰임 |
|---|---|---|
| [GenRank.com](https://www.genrank.com) | `GET /api/v2/questions/results` | 도서 질문별 AI 답변과 답에 나온 이름 |
| [도서관 정보나루](https://www.data4library.kr) | `/api/srchBooks` | 책 이름을 ISBN, 저자, 분류번호와 연결 |
| | `/api/libSrch` | 전국 도서관 목록 |
| | `/api/bookExist` | 도서관별 소장과 대출 가능 여부. 큰 도서관 3곳은 하루 한 번 미리 조회. AI 책장은 하루에 새로 여는 도서관을 30곳으로 제한 |

GenRank 답변은 저장해 두고 쓰며, 매주 새 측정이 나오면 다시 받아 페이지를 새로 만듭니다. 서버가 하루 한 번 확인하고([compose.server.yaml](compose.server.yaml)), 이번 주 답이 없을 때만 GenRank를 부릅니다([collect_books.py](backend/app/jobs/collect_books.py)의 `this_week_results`). 화면을 열 때는 GenRank를 부르지 않습니다.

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
