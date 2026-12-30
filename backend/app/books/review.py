"""검수표(data/review.csv)를 적용한다. 사람이 정한 것이 자동 연결보다 먼저다."""
from dataclasses import asdict

from backend.app.books.matching import (CONFIRMED, EXCLUDED, NEEDS_CHECK, Match, books_titled,
                                        confirm, match, squash, written_by)

COLUMNS = ["이름", "판정", "제목", "저자", "메모"]


def resolve(names, answers, search, review):
    decisions = {row["이름"]: row for row in review}
    return [apply(name, decisions.get(name), answers, search) for name in names]


def apply(name, row, answers, search):
    if row and row["판정"] == EXCLUDED:
        return Match(name, EXCLUDED, row["메모"])
    if row and row["판정"] == CONFIRMED:
        docs = books_titled(row["제목"], search)
        if any(written_by(doc, row["저자"]) for doc in docs):
            return confirm(name, "검수", row["제목"], row["저자"], docs)
        return Match(name, NEEDS_CHECK, "검수한 책을 정보나루에서 찾지 못함")
    return match(name, answers, search)


def rows_to_check(matches, review):
    reviewed = {row["이름"] for row in review}
    return [{"이름": found.name, "판정": NEEDS_CHECK, "제목": "", "저자": "", "메모": found.reason}
            for found in matches if found.status == NEEDS_CHECK and found.name not in reviewed]


def recommended_books(names, matches):
    """확정된 책만 남긴다. 같은 책을 다르게 부른 이름은 한 권으로 합친다."""
    books = {}
    for name, found in zip(names, matches):
        if found.status != CONFIRMED:
            continue
        book = books.setdefault((squash(found.title), squash(found.author)), asdict(found))
        for key in ("models", "questions", "categories"):
            book[key] = sorted({*book.get(key, []), *getattr(name, key)})
    return list(books.values())
