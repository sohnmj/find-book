# PRD

## 목표
AI가 추천한 책 중에서 내 도서관에서 빌릴 수 있는 책을 찾게 한다.

GenRank.com 개발·영상 공모전 2027 개발 트랙 출품작이다. 용어는 `GLOSSARY.md`를 따른다.

## 사용자
주말에 동네 도서관에 가려는데 뭘 빌릴지 못 정한 직장인. 금요일 밤 휴대폰으로 연다.

- 뭘 빌릴지 모른다 → 상황으로 고른다.
- 헛걸음하기 싫다 → 가기 전에 도서관별 대출 상태를 본다.
- 다음 주말에 또 간다 → 추천은 매주, 대출 상태는 매일 바뀌고 읽은 책은 빠진다.

## 핵심 기능
1. **상황 고르기**: 첫 화면에서 상황을 고르고, 연결된 GenRank 질문 하나 또는 "전부"를 고르면 추천 도서가 나온다. "전부"는 취향과 AI 수가 앞선 15권만 보여 준다. 이번 주 추천 도서가 없는 질문은 숨긴다. 상황 이름은 우리가 붙인 것이므로 AI에게 실제로 물은 질문을 함께 보여 준다.
2. **내 도서관**: 지역에서 도서관을 최대 3곳 고르고, 다시 열어도 유지된다. 로그인은 없다.
3. **대출 상태**: 추천 도서마다 도서관별로 대출 가능 / 대출 중 / 소장 안 함 / 확인 못 함 중 하나를 "어제 기준"으로 표시하고, 도서관 홈페이지로 연결한다. 조회 실패를 "소장 안 함"으로 표시하지 않는다.
   결과 위에 추천 도서 중 몇 권이 내 도서관에 있는지, 가장 많은 AI가 추천한 책을 빌릴 수 있는지 문장으로 알려 준다.
4. **빌리러 가기**: 빌릴 책을 담으면 도서관별 쪽지로 묶고, 길 찾기, 도서관 홈페이지, 쪽지 보내기로 잇는다. 예약이나 대출 신청은 하지 않는다.
5. **취향 반영**: 결과에서 "읽었어요"를 눌러 읽은 책을 표시한다. 읽은 책은 결과에서 빠지고, 도서관 분류가 비슷한 추천 도서가 위로 온다. 입력하지 않아도 쓸 수 있다.
6. **정렬**: 대출 가능 → 취향에 가까움 → 추천한 AI 수 순서로 나온다.
7. **빈 결과**: 빌릴 수 있는 책이 없으면 같은 도서 분야의 다른 추천 도서 10권까지 조회해 대출 가능한 책을 보여 준다.
8. **공유와 검색**: 상황과 질문마다 주소, 제목, 설명, 공유 그림이 있고 추천 도서와 측정 주가 첫 HTML에 들어 있다.
9. **이번 주 발견과 예시**: 홈에서 큰 도서관 3곳의 추천 도서 대출 중 비율을 근거와 함께 견주고, 도서관을 고르기 전에도 실제 결과를 예시로 보여 준다.
10. **출처**: 화면에 GenRank.com과 도서관 정보나루를 출처로 표시하고, 질문마다 GenRank 원문으로 연결한다.

## 데이터 범위
- 도서 분야: 순문학, 논픽션, 자기계발, 비즈니스, SF·판타지, 로맨스, 미스터리·스릴러, 전기
- 판본: 책마다 대출이 많은 판본 3개까지만 조회하고, 화면에 "주요 판본 기준"이라고 적는다. 판본이 수십 개인 고전은 모두 조회하면 호출 한도를 넘기기 때문이다.

## 상황과 연결할 질문
질문의 주소와 범위는 `docs/range.md`에 있다.

| 상황 | 질문 slug |
|---|---|
| 책이랑 안 친해요 | `books-best-general-2` |
| 푹 빠져 읽고 싶어요 | `books-thriller-best-general`, `books-thriller-best-general-2`, `books-thriller-best-general-3` |
| 설레고 싶어요 | `books-romance-best-general`, `books-romance-best-general-2` |
| 다른 세계로 떠나고 싶어요 | `sci-fi-books-newcomers-ko`, `books-scifi-best-general`, `books-scifi-best-general-2` |
| 좋은 소설을 읽고 싶어요 | `books-fiction-best-general`, `books-fiction-best-general-4`, `books-fiction-best-general-3` |
| 습관이나 삶을 바꾸고 싶어요 | `books-selfhelp-best-general-2`, `books-selfhelp-best-general-3` |
| 사람 관계가 고민이에요 | `books-selfhelp-best-general-5`, `books-nonfiction-best-general-5` |
| 돈과 경제를 알고 싶어요 | `books-selfhelp-best-general-4`, `books-business-best-general`, `books-business-best-general-4`, `books-business-best-general-2` |
| 교양을 쌓고 싶어요 | `books-nonfiction-best-general-2`, `books-nonfiction-best-general-3`, `books-nonfiction-best-general` |

## 만들지 않을 것
- 아동 도서와 만화
- 베스트셀러·신간 목록 (GenRank의 "요즘 베스트셀러" 질문 포함)
- 관심사 입력 (캠핑, 요리 같은 취미에 맞는 GenRank 질문이 없다)
- 유튜브 시청 기록, 쇼핑·서점 구매 기록 연동
- 회원 가입, 알림, 도서 예약
