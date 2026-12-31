"""화면이 부르는 HTTP API. 사용자가 보낸 도서관과 읽은 책은 저장하지 않는다."""
from datetime import datetime, timedelta, timezone
from functools import partial
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from backend.app import db
from backend.app.books import store as books_store
from backend.app.clients.data4library import check_loan
from backend.app.config import read_env
from backend.app.libraries import store as libraries_store
from backend.app.loans.comparison import latest
from backend.app.loans.shelf import open_shelf, shelf_books
from backend.app.loans.status import loan_statuses
from backend.app.ranking.recommend import by_taste, key, recommend
from backend.app.situations import SITUATIONS

KST = timezone(timedelta(hours=9))
MAX_BOOKS_OF_MANY_QUESTIONS = 15  # 모두 조회하면 정보나루 호출 한도를 빨리 쓴다
SHELF_PART = 20  # 화면이 책을 차례로 꽂도록 나눠 준다
MAX_SHELVES_A_DAY = 30  # 한 곳에 500번쯤 부른다. 추천 조회가 쓸 한도를 남긴다

app = FastAPI()


def database():
    with db.connect() as conn:
        yield conn


def loan_checker():
    return partial(check_loan, key=read_env()["DATA4LIBRARY_API_KEY"])


Database = Annotated[db.psycopg.Connection, Depends(database)]


class ReadBook(BaseModel):
    title: str
    author: str
    class_no: str


class Choice(BaseModel):
    questions: list[str] = Field(min_length=1, max_length=10)
    libraries: list[str] = Field(min_length=1, max_length=3)
    read: list[ReadBook] = Field(max_length=1000)


@app.get("/api/situations")
def situations(conn: Database):
    """상황과 질문마다 추천 도서도 준다. 화면이 도서관을 고르기 전에 보여 주고 페이지를 미리 만든다."""
    texts = books_store.questions_with_books(conn)

    def books(slugs, limit=None):
        return [to_book(book)
                for book in by_taste(books_store.books_of_questions(conn, slugs), [])[:limit]]

    found = [{"slug": situation, "name": name,
              "books": books(slugs, MAX_BOOKS_OF_MANY_QUESTIONS),
              "questions": [{"slug": slug, "text": texts[slug], "books": books([slug])}
                            for slug in slugs if slug in texts]}
             for situation, (name, slugs) in SITUATIONS.items()]
    return {"week": books_store.current_week(conn), "comparison": latest(conn),
            "situations": [situation for situation in found if situation["questions"]]}


@app.get("/api/regions")
def regions(conn: Database):
    return libraries_store.regions(conn)


@app.get("/api/libraries")
def libraries(conn: Database, sido: str, sigungu: str):
    return libraries_store.libraries_in(conn, sido, sigungu)


@app.post("/api/recommendations")
def recommendations(choice: Choice, conn: Database, check: Annotated[object, Depends(loan_checker)]):
    if not set(choice.questions) <= books_store.questions_with_books(conn).keys():
        raise HTTPException(422, "이번 주에 없는 질문입니다.")
    if not libraries_store.exist(conn, choice.libraries):
        raise HTTPException(422, "없는 도서관입니다.")
    today = datetime.now(KST).date()

    def look_up(books):
        return loan_statuses(conn, {key(book): book["isbns"] for book in books},
                             choice.libraries, today, check)

    found = recommend(books_store.books_of_questions(conn, choice.questions),
                      books_store.books_of_same_category(conn, choice.questions),
                      [book.model_dump() for book in choice.read], look_up,
                      limit=MAX_BOOKS_OF_MANY_QUESTIONS if len(choice.questions) > 1 else None)
    return {name: [to_book(book) | {"statuses": book["statuses"]} for book in books]
            for name, books in found.items()}


@app.get("/api/shelves/{library}")
def shelf(library: str, conn: Database, check: Annotated[object, Depends(loan_checker)],
          start: Annotated[int, Query(ge=0)] = 0):
    name = libraries_store.name_of(conn, library)
    if name is None:
        raise HTTPException(422, "없는 도서관입니다.")
    today = datetime.now(KST).date()
    if not open_shelf(conn, library, today, MAX_SHELVES_A_DAY):
        raise HTTPException(429, "오늘 새로 열 수 있는 책장이 다 찼습니다.")
    books = shelf_books(conn)
    part = books[start:start + SHELF_PART]
    statuses = loan_statuses(conn, {key(book): book["isbns"] for book in part}, [library], today, check)
    return {"library": name, "checked_on": today, "total": len(books),
            "books": [to_book(book) | {"status": statuses[key(book)][library]} for book in part]}


def to_book(book):
    return {"title": book["title"], "author": book["author"], "class_no": book["class_no"],
            "ais": len(book["models"])}
