"""화면이 부르는 HTTP API. DB는 실제이고 정보나루만 정해 둔 답으로 대신한다."""
from datetime import date

import pytest
from fastapi.testclient import TestClient

from backend.app.api.main import app, database, loan_checker
from backend.app.books.store import save_books
from backend.app.clients.data4library import LibraryError
from backend.app.libraries.store import save_libraries
from backend.app.loans.comparison import compare

THRILLER, JAPAN, EASY = ("books-thriller-best-general", "books-thriller-best-general-2",
                         "books-best-general-2")
QUESTIONS = [{"slug": THRILLER, "text": "몰입감 있는 스릴러 소설 추천해 줘", "category": "thriller"},
             {"slug": JAPAN, "text": "일본 추리소설 추천해 줘", "category": "thriller"},
             {"slug": EASY, "text": "술술 읽히는 책 추천해 줘", "category": "books"}]
LIBRARIES = [{"libCode": code, "libName": f"도서관{code}", "address": "서울특별시 강북구 길 1",
              "homepage": "https://example.org"} for code in "1234"]


def book(title, isbn, questions, ais=2, class_no="813.7"):
    categories = {q["category"] for q in QUESTIONS if q["slug"] in questions}
    return {"title": title, "author": "저자", "class_no": class_no, "isbns": [isbn],
            "models": [f"ai{n}" for n in range(ais)], "questions": questions,
            "categories": sorted(categories)}


@pytest.fixture
def client(conn):
    loans = {}
    app.dependency_overrides[database] = lambda: conn
    app.dependency_overrides[loan_checker] = lambda: lambda library, isbn: loans.get(
        isbn, (False, False))
    save_libraries(conn, LIBRARIES)
    save_books(conn, "2026-12-27", QUESTIONS, [
        book("종의 기원", "a", [THRILLER], ais=5), book("화차", "b", [JAPAN]),
        book("악의", "c", [JAPAN, THRILLER])])
    test_client = TestClient(app)
    test_client.loans = loans
    yield test_client
    app.dependency_overrides.clear()


def ask(client, questions, **more):
    return client.post("/api/recommendations",
                       json={"questions": questions, "libraries": ["1"], "read": [], **more})


def test_상황마다_이번_주_추천_도서가_있는_질문만_보여_준다(client):
    found = client.get("/api/situations").json()

    assert found["week"] == "2026-12-27"
    [situation] = found["situations"]
    assert (situation["slug"], situation["name"]) == ("thriller", "푹 빠져 읽고 싶어요")
    assert [(q["slug"], q["text"]) for q in situation["questions"]] == [
        (THRILLER, "몰입감 있는 스릴러 소설 추천해 줘"), (JAPAN, "일본 추리소설 추천해 줘")]


def test_도서관을_고르기_전에_볼_추천_도서를_많은_AI가_추천한_순서로_준다(client):
    [situation] = client.get("/api/situations").json()["situations"]

    assert situation["questions"][0]["books"] == [
        {"title": "종의 기원", "author": "저자", "class_no": "813.7", "ais": 5},
        {"title": "악의", "author": "저자", "class_no": "813.7", "ais": 2}]
    assert [b["title"] for b in situation["questions"][1]["books"]] == ["악의", "화차"]
    assert [b["title"] for b in situation["books"]] == ["종의 기원", "악의", "화차"]


def test_상황의_추천_도서도_앞선_15권만_준다(client, conn):
    save_books(conn, "2026-12-27", QUESTIONS, [
        book(f"책 {n:02}", f"i{n}", [THRILLER if n % 2 else JAPAN], ais=n) for n in range(1, 21)])

    [situation] = client.get("/api/situations").json()["situations"]

    assert [b["title"] for b in situation["books"]] == [f"책 {n:02}" for n in range(20, 5, -1)]


def test_지역을_고르면_도서관이_나온다(client):
    assert client.get("/api/regions").json() == {"서울특별시": ["강북구"]}
    found = client.get("/api/libraries", params={"sido": "서울특별시", "sigungu": "강북구"}).json()
    assert [library["name"] for library in found] == ["도서관1", "도서관2", "도서관3", "도서관4"]


def test_질문의_추천_도서를_대출_상태와_함께_준다(client):
    client.loans["c"] = (True, True)

    found = ask(client, [THRILLER]).json()

    assert found["books"][0] == {"title": "악의", "author": "저자", "class_no": "813.7", "ais": 2,
                                 "statuses": {"1": "대출 가능"}}
    assert [b["title"] for b in found["books"]] == ["악의", "종의 기원"]
    assert found["alternatives"] == []


def test_빌릴_책이_없으면_질문과_같은_분야의_책을_찾는다(client):
    client.loans["b"] = (True, True)

    found = ask(client, [THRILLER]).json()

    assert [b["title"] for b in found["alternatives"]] == ["화차"]


def test_읽은_책은_나오지_않는다(client):
    read = [{"title": "종의 기원", "author": "저자", "class_no": "813.7"}]

    found = ask(client, [THRILLER], read=read).json()

    assert [b["title"] for b in found["books"]] == ["악의"]


def test_전부를_고르면_앞선_15권만_준다(client, conn):
    save_books(conn, "2026-12-27", QUESTIONS, [
        book(f"책 {n:02}", f"i{n}", [THRILLER if n % 2 else JAPAN], ais=n) for n in range(1, 21)])

    found = ask(client, [THRILLER, JAPAN]).json()

    assert sorted(b["title"] for b in found["books"]) == [f"책 {n:02}" for n in range(6, 21)]


@pytest.mark.parametrize("libraries", [[], ["1", "2", "3", "4"], ["없는 도서관"]])
def test_도서관은_실제로_있는_곳을_1곳에서_3곳까지_고른다(client, libraries):
    assert ask(client, [THRILLER], libraries=libraries).status_code == 422


def test_모르는_질문은_거절한다(client):
    assert ask(client, ["없는-질문"]).status_code == 422


BIG_LIBRARIES = {"1": "서울 도서관1", "2": "대전 도서관2"}


def test_큰_도서관들의_대출_상태를_조회한_날짜와_함께_준다(client, conn):
    checked = {("1", "a"): (True, True), ("1", "b"): (True, False)}

    compare(conn, BIG_LIBRARIES, date(2026, 12, 30),
            lambda library, isbn: checked.get((library, isbn), (False, False)))

    found = client.get("/api/situations").json()["comparison"]
    assert (found["checked_on"], found["libraries"]) == ("2026-12-30", [
        {"code": "1", "name": "서울 도서관1", "homepage": "https://example.org"},
        {"code": "2", "name": "대전 도서관2", "homepage": "https://example.org"}])
    assert {b["title"]: b["statuses"] for b in found["books"]} == {
        "종의 기원": {"1": "대출 가능", "2": "소장 안 함"},
        "화차": {"1": "대출 중", "2": "소장 안 함"},
        "악의": {"1": "소장 안 함", "2": "소장 안 함"}}


def test_확인하지_못한_책이_많은_날은_지난_비교를_그대로_둔다(client, conn):
    def fail(library, isbn):
        raise LibraryError("한도 초과")

    assert client.get("/api/situations").json()["comparison"] is None
    assert compare(conn, BIG_LIBRARIES, date(2026, 12, 30), lambda *_: (True, True))
    assert not compare(conn, BIG_LIBRARIES, date(2026, 12, 31), fail)

    assert client.get("/api/situations").json()["comparison"]["checked_on"] == "2026-12-30"
