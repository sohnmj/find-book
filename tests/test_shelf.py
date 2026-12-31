"""도서관 한 곳의 AI 책장. 추천 도서를 나눠 조회하고, 하루에 새로 여는 도서관 수를 제한한다."""
from backend.app.api import main
from backend.app.books.store import save_books
from test_api import QUESTIONS, THRILLER, book, client  # noqa: F401


def shelf(client, library="1", start=0):
    return client.get(f"/api/shelves/{library}", params={"start": start})


def test_추천_도서를_많은_AI가_추천한_순서로_대출_상태와_함께_준다(client):
    client.loans.update(a=(True, False), b=(True, True))

    found = shelf(client).json()

    assert (found["library"], found["total"]) == ("도서관1", 3)
    assert found["books"] == [
        {"title": "종의 기원", "author": "저자", "class_no": "813.7", "ais": 5, "status": "대출 중"},
        {"title": "악의", "author": "저자", "class_no": "813.7", "ais": 2, "status": "소장 안 함"},
        {"title": "화차", "author": "저자", "class_no": "813.7", "ais": 2, "status": "대출 가능"}]


def test_책이_많으면_20권씩_나눠_주고_빠지거나_겹치는_책이_없다(client, conn):
    save_books(conn, "2026-12-27", QUESTIONS,
               [book(f"책{n:02}", f"i{n}", [THRILLER]) for n in range(45)])

    parts = [shelf(client, start=start).json()["books"] for start in (0, 20, 40)]

    assert [len(part) for part in parts] == [20, 20, 5]
    assert len({one["title"] for part in parts for one in part}) == 45


def test_없는_도서관은_422다(client):
    assert shelf(client, "없는곳").status_code == 422


def test_하루에_새로_여는_도서관이_한도를_넘으면_429다(client, monkeypatch):
    monkeypatch.setattr(main, "MAX_SHELVES_A_DAY", 2)

    assert [shelf(client, code).status_code for code in "123"] == [200, 200, 429]
    assert shelf(client, "1", start=20).status_code == 200  # 이미 연 도서관은 계속 볼 수 있다
