"""추천 도서의 순서를 정한다. 외부 API와 DB를 직접 부르지 않는다."""
from backend.app.loans.status import AVAILABLE, UNKNOWN

MAX_ALTERNATIVES = 10  # 한 분야를 모두 조회하면 정보나루 호출 한도를 넘긴다


def recommend(books, others, read, look_up, limit=None):
    """books는 고른 질문의 책, others는 같은 도서 분야의 책이다.

    look_up(책 목록)은 {(제목, 저자): {도서관: 대출 상태}}를 돌려준다.
    limit가 있으면 취향과 AI 수가 앞선 책만 조회한다.
    """
    books = by_taste(without(books, read), read)
    items = with_statuses(books[:limit], look_up)
    items.sort(key=lambda item: not is_available(item))  # 안정 정렬이라 취향 순서가 유지된다

    alternatives = []
    if nothing_to_borrow(items):
        others = by_taste(without(others, read + books), read)[:MAX_ALTERNATIVES]
        alternatives = [item for item in with_statuses(others, look_up) if is_available(item)]
    return {"books": items, "alternatives": alternatives}


def without(books, excluded):
    keys = {key(book) for book in excluded}
    return [book for book in books if key(book) not in keys]


def by_taste(books, read):
    return sorted(books, key=lambda book: (-closeness(book, read), -len(book["models"]),
                                           book["title"]))


def closeness(book, read):
    """도서관 분류번호로 본 취향. 813(한국 소설)이 같으면 2, 8(문학)만 같으면 1이다."""
    one = book["class_no"]
    others = [other["class_no"] for other in read if one and other["class_no"]]
    if any(one[:3] == other[:3] for other in others):
        return 2
    return int(any(one[0] == other[0] for other in others))


def with_statuses(books, look_up):
    statuses = look_up(books) if books else {}
    return [book | {"statuses": statuses[key(book)]} for book in books]


def nothing_to_borrow(items):
    """모두 "확인 못 함"이거나 도서관을 고르지 않았으면 빌릴 책이 없다고 단정하지 않는다."""
    statuses = {status for item in items for status in item["statuses"].values()}
    return AVAILABLE not in statuses and bool(statuses - {UNKNOWN})


def is_available(item):
    return AVAILABLE in item["statuses"].values()


def key(book):
    return book["title"], book["author"]
