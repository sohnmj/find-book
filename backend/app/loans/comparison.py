"""큰 도서관 몇 곳에서 추천 도서를 빌릴 수 있는지 하루 한 번 견준다.

도서관을 고르기 전에 보여 줄 예시와 "이번 주 발견"의 재료다.
"""
from psycopg.types.json import Jsonb

from backend.app.books import store as books_store
from backend.app.loans.status import UNKNOWN, loan_statuses
from backend.app.ranking.recommend import key
from backend.app.situations import SITUATIONS

LIBRARIES = {"111467": "서울 마포중앙도서관", "121008": "부산 시민도서관",
             "125003": "대전 한밭도서관"}  # 첫 도서관을 화면의 예시로 쓴다
MAX_UNKNOWN = 0.05  # 확인하지 못한 책이 이보다 많으면 비율을 믿을 수 없다


def compare(conn, libraries, today, check):
    """화면에 나오는 질문의 책을 모두 조회해 저장한다. 저장했으면 True."""
    slugs = [slug for _, questions in SITUATIONS.values() for slug in questions]
    books = books_store.books_of_questions(conn, slugs)
    statuses = loan_statuses(conn, {key(book): book["isbns"] for book in books},
                             list(libraries), today, check)
    found = [status for by_library in statuses.values() for status in by_library.values()]
    if not found or found.count(UNKNOWN) > len(found) * MAX_UNKNOWN:
        return False
    homepages = {row["code"]: row["homepage"] for row in conn.execute(
        "SELECT code, homepage FROM libraries WHERE code = ANY(%s)", (list(libraries),))}
    body = {
        "libraries": [{"code": code, "name": name, "homepage": homepages.get(code, "")}
                      for code, name in libraries.items()],
        "books": [{"title": book["title"], "author": book["author"], "ais": len(book["models"]),
                   "statuses": statuses[key(book)]} for book in books]}
    conn.execute("INSERT INTO comparisons VALUES (%s, %s) ON CONFLICT (checked_on)"
                 " DO UPDATE SET body = excluded.body", (today, Jsonb(body)))
    return True


def latest(conn):
    row = conn.execute("SELECT * FROM comparisons ORDER BY checked_on DESC LIMIT 1").fetchone()
    return row and {"checked_on": row["checked_on"], **row["body"]}
