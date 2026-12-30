"""추천 도서 + 대출 상태 + 읽은 책 → 화면에 나올 순서."""
from backend.app.ranking.recommend import recommend


def book(title, class_no="813.7", ais=2):
    return {"title": title, "author": "저자", "class_no": class_no,
            "models": [f"ai{n}" for n in range(ais)]}


def in_library(asked=None, **statuses):
    """책마다 정해 둔 대출 상태를 준다. 적지 않은 책은 소장 안 함이다."""
    def look_up(books):
        if asked is not None:
            asked.extend(b["title"] for b in books)
        return {(b["title"], b["author"]): {"내 도서관": statuses.get(b["title"], "소장 안 함")}
                for b in books}
    return look_up


def titles(items):
    return [item["title"] for item in items]


def test_대출_가능한_책이_먼저_나온다():
    found = recommend([book("대출중", ais=6), book("가능")], [], [],
                      in_library(대출중="대출 중", 가능="대출 가능"))

    assert titles(found["books"]) == ["가능", "대출중"]
    assert found["books"][0]["statuses"] == {"내 도서관": "대출 가능"}


def test_대출_상태가_같으면_취향에_가까운_책이_먼저_나온다():
    books = [book("경제", "320.1", ais=6), book("일본소설", "833.6", ais=5), book("한국소설", "813.62")]

    found = recommend(books, [], [book("읽은 한국소설", "813.7")], in_library())

    assert titles(found["books"]) == ["한국소설", "일본소설", "경제"]


def test_취향까지_같으면_더_많은_AI가_추천한_책이_먼저_나온다():
    found = recommend([book("둘", ais=2), book("넷", ais=4)], [], [], in_library())

    assert titles(found["books"]) == ["넷", "둘"]


def test_분류를_모르는_책은_취향에_가깝다고_보지_않는다():
    books = [book("분류 모름", ""), book("한국소설", "813.7")]

    found = recommend(books, [], [book("읽은 책", ""), book("읽은 소설", "813")], in_library())

    assert titles(found["books"]) == ["한국소설", "분류 모름"]


def test_읽은_책은_빼고_조회하지도_않는다():
    asked = []

    found = recommend([book("읽음"), book("안 읽음")], [], [book("읽음")],
                      in_library(asked, **{"안 읽음": "대출 가능"}))

    assert titles(found["books"]) == asked == ["안 읽음"]


def test_빌릴_책이_없으면_같은_분야에서_빌릴_수_있는_책을_따로_보여_준다():
    others = [book("다른 가능"), book("다른 대출중"), book("읽음")]

    found = recommend([book("대출중")], others, [book("읽음")],
                      in_library(대출중="대출 중", 읽음="대출 가능",
                                 **{"다른 가능": "대출 가능", "다른 대출중": "대출 중"}))

    assert titles(found["books"]) == ["대출중"]
    assert titles(found["alternatives"]) == ["다른 가능"]


def test_빌릴_책이_있으면_다른_책을_조회하지_않는다():
    asked = []

    found = recommend([book("가능")], [book("다른 책")], [], in_library(asked, 가능="대출 가능"))

    assert (found["alternatives"], asked) == ([], ["가능"])


def test_모두_확인_못_했으면_빌릴_책이_없다고_단정하지_않는다():
    asked = []

    found = recommend([book("모름")], [book("다른 책")], [], in_library(asked, 모름="확인 못 함"))

    assert (found["alternatives"], asked) == ([], ["모름"])


def test_다른_책은_취향과_AI_수가_앞선_10권까지만_조회한다():
    asked = []
    others = [book(f"다른 {n}", ais=n) for n in range(1, 13)]

    recommend([book("대출중")], others, [], in_library(asked, 대출중="대출 중"))

    assert asked[1:] == [f"다른 {n}" for n in range(12, 2, -1)]


def test_이미_나온_책은_다른_책으로_다시_나오지_않는다():
    asked = []

    recommend([book("대출중")], [book("대출중")], [], in_library(asked, 대출중="대출 중"))

    assert asked == ["대출중"]
