"""대출 상태를 조회하고 하루 동안 저장한다. 정보나루의 상태는 전날 기준이라 하루에 한 번이면 된다."""
from concurrent.futures import ThreadPoolExecutor

from backend.app.clients.data4library import LibraryError

AVAILABLE, ON_LOAN, NOT_HELD, UNKNOWN = "대출 가능", "대출 중", "소장 안 함", "확인 못 함"
PARALLEL_CALLS = 8


def loan_statuses(conn, books, library_codes, today, check):
    """books는 {책: [ISBN]}이다. {책: {도서관 코드: 대출 상태}}를 돌려준다.

    check(도서관 코드, ISBN)는 (소장, 대출 가능)을 돌려주고 실패하면 LibraryError를 낸다.
    """
    saved = saved_checks(conn, books, library_codes, today)
    new = {}

    def lookup(library_code, isbn):
        key = library_code, isbn
        if key not in saved:
            new[key] = check(library_code, isbn)
        return saved.get(key) or new[key]

    pairs = [(book, code) for book in books for code in library_codes]
    with ThreadPoolExecutor(PARALLEL_CALLS) as pool:
        statuses = list(pool.map(lambda pair: combine(books[pair[0]], pair[1], lookup), pairs))
    save_checks(conn, new, today)

    found = {book: {} for book in books}
    for (book, code), status in zip(pairs, statuses):
        found[book][code] = status
    return found


def combine(isbns, library_code, lookup):
    """판본을 차례로 보다가 빌릴 수 있는 것을 찾으면 멈춘다. 호출 한도를 아끼기 위해서다."""
    failed = held = False
    for isbn in isbns:
        try:
            has_book, loan_available = lookup(library_code, isbn)
        except LibraryError:
            failed = True
            continue
        if loan_available:
            return AVAILABLE
        held = held or has_book
    if failed:
        return UNKNOWN
    return ON_LOAN if held else NOT_HELD


def saved_checks(conn, books, library_codes, today):
    isbns = [isbn for editions in books.values() for isbn in editions]
    rows = conn.execute(
        "SELECT * FROM loan_checks WHERE checked_on = %s AND library_code = ANY(%s)"
        " AND isbn = ANY(%s)", (today, library_codes, isbns))
    return {(row["library_code"], row["isbn"]): (row["has_book"], row["loan_available"])
            for row in rows}


def save_checks(conn, checks, today):
    with conn.transaction():
        conn.cursor().executemany(
            "INSERT INTO loan_checks VALUES (%s, %s, %s, %s, %s)"
            " ON CONFLICT (library_code, isbn) DO UPDATE SET checked_on = excluded.checked_on,"
            " has_book = excluded.has_book, loan_available = excluded.loan_available",
            [(code, isbn, today, *answer) for (code, isbn), answer in sorted(checks.items())])
