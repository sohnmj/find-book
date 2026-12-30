"""추천 도서의 판본들을 내 도서관에서 조회해 대출 상태로 바꾼다."""
from datetime import date

from backend.app.clients.data4library import LibraryError
from backend.app.loans.status import loan_statuses

TODAY, TOMORROW = date(2026, 12, 31), date(2027, 1, 1)
AVAILABLE, ON_LOAN, NOT_HELD = (True, True), (True, False), (False, False)


class Library:
    """정보나루 대신 정해 둔 답을 주고, 호출을 기록한다. 답이 없는 ISBN은 조회 실패다."""

    def __init__(self, **answers):
        self.answers, self.calls = answers, []

    def __call__(self, library_code, isbn):
        self.calls.append((library_code, isbn))
        if isbn not in self.answers:
            raise LibraryError("조회 실패")
        return self.answers[isbn]


def status(conn, library, isbns, today=TODAY):
    return loan_statuses(conn, {"모순": isbns}, ["도서관"], today, library)["모순"]["도서관"]


def test_빌릴_수_있으면_대출_가능이다(conn):
    assert status(conn, Library(a=AVAILABLE), ["a"]) == "대출 가능"


def test_소장하지만_빌릴_수_없으면_대출_중이다(conn):
    assert status(conn, Library(a=ON_LOAN), ["a"]) == "대출 중"


def test_어느_판본도_없으면_소장_안_함이다(conn):
    assert status(conn, Library(a=NOT_HELD, b=NOT_HELD), ["a", "b"]) == "소장 안 함"


def test_판본_하나라도_빌릴_수_있으면_대출_가능이다(conn):
    assert status(conn, Library(a=NOT_HELD, b=ON_LOAN, c=AVAILABLE), ["a", "b", "c"]) == "대출 가능"


def test_조회에_실패하면_소장_안_함이_아니라_확인_못_함이다(conn):
    assert status(conn, Library(a=NOT_HELD), ["a", "실패"]) == "확인 못 함"


def test_일부_판본의_조회에_실패해도_빌릴_수_있는_판본이_있으면_대출_가능이다(conn):
    assert status(conn, Library(b=AVAILABLE), ["실패", "b"]) == "대출 가능"


def test_같은_날_다시_조회하면_정보나루를_부르지_않는다(conn):
    status(conn, Library(a=ON_LOAN), ["a"])
    again = Library()

    assert status(conn, again, ["a"]) == "대출 중"
    assert again.calls == []


def test_다음_날에는_다시_조회한다(conn):
    status(conn, Library(a=ON_LOAN), ["a"])

    assert status(conn, Library(a=AVAILABLE), ["a"], TOMORROW) == "대출 가능"


def test_실패한_조회는_저장하지_않고_다시_시도한다(conn):
    status(conn, Library(), ["a"])

    assert status(conn, Library(a=AVAILABLE), ["a"]) == "대출 가능"


def test_빌릴_수_있는_판본을_찾으면_나머지_판본은_조회하지_않는다(conn):
    library = Library(a=AVAILABLE, b=AVAILABLE)
    status(conn, library, ["a", "b"])

    assert library.calls == [("도서관", "a")]


def test_책과_도서관마다_따로_답한다(conn):
    answers = {("강북", "a"): AVAILABLE, ("중구", "a"): NOT_HELD,
               ("강북", "b"): ON_LOAN, ("중구", "b"): AVAILABLE}

    found = loan_statuses(conn, {"모순": ["a"], "토지": ["b"]}, ["강북", "중구"], TODAY,
                          lambda library, isbn: answers[library, isbn])

    assert found == {"모순": {"강북": "대출 가능", "중구": "소장 안 함"},
                     "토지": {"강북": "대출 중", "중구": "대출 가능"}}
