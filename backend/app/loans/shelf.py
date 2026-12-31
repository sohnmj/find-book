"""도서관 한 곳의 AI 책장에 꽂을 추천 도서."""
from backend.app.books import store as books_store
from backend.app.situations import SITUATIONS


def shelf_books(conn):
    """화면에 나오는 질문의 추천 도서 전부. 나눠 받아도 어긋나지 않게 순서를 고정한다."""
    slugs = [slug for _, questions in SITUATIONS.values() for slug in questions]
    return sorted(books_store.books_of_questions(conn, slugs),
                  key=lambda book: (-len(book["models"]), book["title"], book["author"]))


def open_shelf(conn, library_code, today, limit):
    """오늘 이미 연 책장이거나 새로 열 자리가 있으면 True. 정보나루 한도를 다른 조회와 나눠 쓴다."""
    conn.execute("DELETE FROM shelves WHERE opened_on < %s", (today,))
    conn.execute("INSERT INTO shelves SELECT %s, %s WHERE (SELECT count(*) FROM shelves) < %s"
                 " ON CONFLICT DO NOTHING", (library_code, today, limit))
    return conn.execute("SELECT 1 FROM shelves WHERE library_code = %s", (library_code,)).fetchone() is not None
