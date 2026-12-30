# GenRank에 도서를 물어볼 수 있는 범위

2026-12-30에 한국어 API를 직접 조회해 정리했다. 추천 수는 2026-12-27 측정 주 기준이며 매주 바뀐다.

## 결론
- **새 질문은 할 수 없다.** 정해진 질문에 AI들이 매주 한 답을 읽기만 한다.
- 도서 질문은 69개다. 55개는 측정 대상이고(그중 3개는 아직 첫 측정 전), 14개는 은퇴해 지난 답만 남아 있다.
- 성인 도서 질문은 45개다. 도서관 대출과 맞지 않는 웹소설 질문 1개를 빼면 44개를 쓸 수 있고, 그중 1개는 아직 측정된 답이 없다.
- 사용자의 취향, 나이, 상황을 API에 넘겨 맞춤 답을 받을 수 없다. 화면의 선택지를 아래 질문에 미리 연결해야 한다.

## 되는 것과 안 되는 것

| 하고 싶은 것 | 가능 | 방법 |
|---|---|---|
| 정해진 질문의 AI별 답변 원문, 답에 나온 이름(작가, 서점 등 책이 아닌 것 포함), 인용 출처 | O | `/questions/{slug}/results` |
| 여러 질문의 최신 결과를 한 번에 | O | `/questions/results` (최대 50개, 하루·월 한도는 질문 수만큼 차감) |
| 도서 분야 순위와 지난주 순위 | O | `/categories/{key}/rankings` |
| 순위의 주별 변화 | O | `/categories/{key}/history`, `/questions/{slug}/history` |
| 어느 AI가 몇 번 말했는지 | O | 질문별은 `/questions/{slug}/results`의 `cells_4w`, 분야별은 `/categories/{key}/matrix` (둘 다 4주 합계, 분야별은 상위 최대 50개) |
| 같은 답에 함께 나온 이름 | O | `/entities/{id}/graph` |
| 책 이름으로 찾기 | O | `/entities/search` |
| 자유롭게 쓴 질문에 답 받기 | X | API로는 제안할 수 없다. 사이트에서 제안해도 심사가 매월 넷째 수요일이라 다음은 2027-01-27, 공모전 마감 뒤다 |
| "퇴근길에 읽을 책"처럼 조건을 넣어 답 받기 | X | 비슷한 기존 질문에 연결한다 |
| ISBN, 저자, 분류번호 | X | 해당 필드가 없다. 도서관 정보나루에서 가져온다 |
| 책 소개 | 확인 못 함 | `/entities/{id}`에 `description`이 있지만 비어 있을 수 있고, 책마다 따로 호출해야 한다 |
| 지역별 도서 추천 | X | 조회한 도서 질문은 모두 전국 단위다 |

## 호출 한도
키 하나에 **분당 10회, 하루 100회, 월 1,000회**다. 하루와 월은 한국 시간 기준이다. 여러 질문을 한 번에 요청해도 하루·월 한도는 질문 수만큼 차감된다.

- 화면 요청 때 GenRank를 부르지 않는다. 주 1회 수집해 DB에 저장한다.
- 실제로는 베스트셀러 질문도 빼고 43개를 매주 받는다(`backend/app/questions.py`). 월 172~215회다. 재시도와 개발 중 호출은 별도다.
- 책마다 따로 호출하면 하루 100회를 쉽게 넘는다. 책별 조회는 쓰지 않는다.
- 요청 경로와 매개변수는 GenRank에 12개월간 기록된다. 사용자가 입력한 내용을 넣지 않는다.

## 수집할 때 확인할 것
- **오래된 답:** 응답에 `X-GenRank-Stale` 헤더가 있으면 예전에 계산한 답이다. `week_start`도 함께 확인하고, 지난 답을 이번 주 답으로 저장하지 않는다.
- **AI별 실패:** `responses[].status`는 `ok`, `empty`, `failed` 중 하나다. 실패한 AI가 있으면 "2곳 이상" 판정이 달라질 수 있다.
- **바뀐 id와 질문:** 합쳐진 이름의 옛 id는 301과 `redirected_to`, 삭제된 이름은 410으로 답한다. 은퇴한 질문은 `status: retired`와 `replaced_by`를 준다.

## 성인 도서 질문 45개
"추천 수"는 그 질문의 답에 나온 이름 중 AI 2곳 이상이 말한 것의 수다. 2곳은 이 표의 질문 전체를 합쳐 세고, 같은 회사의 AI라도 `model_id`가 다르면 따로 센다(예: 네이버의 두 답변). ISBN 연결 전이라 책이 아닌 이름이 섞여 있고 같은 책이 다른 이름으로 나뉘어 있기도 하다. 실제로 보여 줄 책은 대체로 더 적다.

| 분야 | 질문 | 추천 수 | slug |
|---|---|---|---|
| 전체 도서 | 책 잘 안 읽는 사람도 술술 읽히는 책 추천해 줘 | 14 | `books-best-general-2` |
| 전체 도서 | 요즘 베스트셀러 책 뭐 있어? (아동서·만화도 섞여 나온다) | 18 | `books-best-general` |
| 순문학 | 한국 현대 소설 추천해 줘 | 18 | `books-fiction-best-general` |
| 순문학 | 읽기 좋은 일본 소설 추천해 줘 | 13 | `books-fiction-best-general-4` |
| 순문학 | 교과서에 나오는 한국 단편소설 추천해 줘 | 9 | `books-fiction-best-general-2` |
| 순문학 | 가장 호평받는 현대 소설은? | 14 | `contemporary-novels-acclaimed-ko` |
| 순문학 | 노벨문학상 받은 작가 작품 중에 읽을 만한 거 추천해 줘 | 14 | `books-fiction-best-general-3` |
| 순문학 | 역대 최고의 소설은? | 20 | `fiction-novels-all-time-ko` |
| 일반 논픽션 | 읽을 만한 최고의 논픽션 책은? | 16 | `non-fiction-books-read-ko` |
| 일반 논픽션 | 요즘 인기 있는 에세이 추천해 줘 | 9 | `books-nonfiction-best-general-4` |
| 일반 논픽션 | 심리학 입문서로 좋은 책 추천해 줘 | 9 | `books-nonfiction-best-general-5` |
| 일반 논픽션 | 쉽게 읽히는 과학 교양서 추천해 줘 | 10 | `books-nonfiction-best-general-2` |
| 일반 논픽션 | 재밌게 읽을 수 있는 역사책 추천해 줘 | 9 | `books-nonfiction-best-general-3` |
| 일반 논픽션 | 교양 쌓기 좋은 인문학 책 추천해 줘 | 11 | `books-nonfiction-best-general` |
| 자기계발 | 요즘 많이 읽는 자기계발서 추천해 줘 | 11 | `books-selfhelp-best-general` |
| 자기계발 | 습관 만드는 데 도움 되는 책 추천해 줘 | 8 | `books-selfhelp-best-general-2` |
| 자기계발 | 20대가 읽으면 좋은 자기계발서 뭐 있어? | 14 | `books-selfhelp-best-general-3` |
| 자기계발 | 가장 임팩트 있는 자기계발 도서는? | 10 | `personal-development-books-impactful-ko` |
| 자기계발 | 인간관계에 도움 되는 책 추천해 줘 | 7 | `books-selfhelp-best-general-5` |
| 자기계발 | 부자 마인드를 기르는 책 추천해 줘 | 11 | `books-selfhelp-best-general-4` |
| 비즈니스 | 가장 추천되는 리더십 책은? | 9 | `leadership-books-ko` |
| 비즈니스 | 창업가에게 가장 좋은 비즈니스 책은? | 12 | `business-books-entrepreneurs-ko` |
| 비즈니스 | 주식 투자 공부하기 좋은 책 추천해 줘 | 7 | `books-business-best-general` |
| 비즈니스 | 부동산 공부할 때 읽을 책 추천해 줘 | 4 | `books-business-best-general-2` |
| 비즈니스 | 마케터들이 많이 읽는 책 추천해 줘 | 9 | `books-business-best-general-3` |
| 비즈니스 | 경제 흐름 이해하는 데 좋은 책 추천해 줘 | 5 | `books-business-best-general-4` |
| SF·판타지 | 꼭 읽어야 할 판타지 시리즈는? | 14 | `fantasy-series-considered-essential-ko` |
| SF·판타지 | 입문자에게 가장 좋은 SF 책은? | 10 | `sci-fi-books-newcomers-ko` |
| SF·판타지 | 한국 SF 소설 추천해 줘 | 9 | `books-scifi-best-general` |
| SF·판타지 | 역대 최고의 SF 소설은? | 12 | `science-fiction-novels-ever-written-ko` |
| SF·판타지 | 한국 판타지 소설 명작 추천해 줘 | 14 | `books-scifi-best-general-2` |
| 로맨스 | 한국 로맨스 소설 추천해 줘 | 10 | `books-romance-best-general` |
| 로맨스 | 역대 최고의 로맨스 소설은? | 15 | `romance-novels-all-time-ko` |
| 로맨스 | 가장 좋은 현대 로맨스 소설은? | 12 | `contemporary-romance-books-ko` |
| 로맨스 | 영화로 만들어진 로맨스 소설 추천해 줘 | 10 | `books-romance-best-general-2` |
| 로맨스 | 로맨스 판타지 웹소설 인기작 추천해 줘 (**쓰지 않음**: 웹소설) | 아직 측정 전 | `romance-fantasy-web-novels` |
| 미스터리·스릴러 | 역대 최고의 미스터리 소설은? | 13 | `mystery-novels-ever-written-ko` |
| 미스터리·스릴러 | 몰입감 있는 스릴러 소설 추천해 줘 | 13 | `books-thriller-best-general` |
| 미스터리·스릴러 | 일본 추리소설 추천해 줘 | 10 | `books-thriller-best-general-2` |
| 미스터리·스릴러 | 한국 추리나 스릴러 소설 추천해 줘 | 10 | `books-thriller-best-general-3` |
| 전기·회고록 | 역대 최고의 전기는? | 6 | `biographies-ever-written-ko` |
| 전기·회고록 | 가장 영감을 주는 회고록은? | 9 | `memoirs-inspiring-read-ko` |
| 전기·회고록 | 영향력 있는 리더를 다룬 최고의 전기는? | 7 | `biographies-influential-leaders-ko` |
| 전기·회고록 | 기업가 자서전이나 평전 추천해 줘 | 8 | `books-biography-best-general` |
| 전기·회고록 | 과학자나 예술가 평전 추천해 줘 | 아직 측정 전 | `scientist-artist-critical-biographies` |

## 이번에 쓰지 않는 질문
**아동·만화 10개** (PRD의 제외 범위)
- 초등학생 필독서 추천해 줘
- 슈퍼히어로 코믹스 명작 추천해 줘
- 3~5세 아이 그림책 추천해 줘
- 아이들이 좋아하는 학습만화 추천해 줘
- 역대 최고의 어린이 책은?
- 역대 최고의 그래픽 노블은?
- 한국 작가 창작 그림책 추천해 줘
- 입문자에게 가장 좋은 그래픽 노블은?
- 아이에게 가치관을 가르치기 좋은 책은?
- 어른이 읽기 좋은 교양 만화 추천해 줘

**은퇴한 질문 14개**: 새 답이 쌓이지 않는다. 대부분 위의 질문으로 대체됐다.

**책과 가까운 다른 분야**: 웹소설, 웹툰, 웹툰·웹소설 플랫폼, 전자책 리더기, 실물 미디어·소장판. 도서관 대출과 맞지 않아 제외한다.

**다른 언어**: 영어 80개, 일본어 28개. 별도 지수이므로 한국어 결과와 섞지 않는다.

## 물어볼 수 없는 주제
위 45개 질문에 직접 다루는 것이 없는 주제다. 화면 선택지로 만들지 않는다.
- 요리, 여행, 캠핑, 사진 같은 취미
- 시, 희곡, 예술, 종교, 철학만 따로
- 건강, 육아, 외국어, 컴퓨터, 수험서
- 분량, 출간 연도처럼 값을 직접 지정하는 조건

난이도와 최신성은 자유롭게 지정할 수 없지만 "술술 읽히는", "입문", "요즘", "현대"가 들어간 질문에 연결할 수 있다.

## 일정에 영향을 주는 변경
GenRank가 공지한 집계 방식 변경이다.

| 날짜 | 버전 | 영향 |
|---|---|---|
| 2027-01-03 | 7.4, 7.5 | 분야와 질문이 늘고, 구매처로만 언급된 서점 등은 순위에서 빠진다. 도서 질문이 늘었는지는 측정 뒤 다시 확인한다 |
| 2027-01-10 | 8.0 | 한국어 지수에 Grok과 Perplexity가 추가된다. "AI 6곳"이라는 문구와 추천 수가 달라진다 |

8.0은 공모전 마감(2027-01-11) 하루 전에 적용된다. AI 수를 코드나 문구에 고정하지 않고 응답에서 센다. 주 버전이 다른 순위는 서로 비교하지 않는다.
