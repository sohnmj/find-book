"""화면이 부르는 HTTP API. 사용자가 보낸 도서관과 읽은 책은 저장하지 않는다."""
from datetime import datetime, timedelta, timezone
from functools import partial
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from backend.app import db
from backend.app.books import store as books_store
from backend.app.clients.data4library import check_loan
from backend.app.config import read_env
from backend.app.libraries import store as libraries_store
from backend.app.loans.status import loan_statuses
from backend.app.ranking.recommend import key, recommend
from backend.app.situations import SITUATIONS

KST = timezone(timedelta(hours=9))
MAX_BOOKS_OF_MANY_QUESTIONS = 15  # 모두 조회하면 정보나루 호출 한도를 빨리 쓴다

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
    texts = books_store.questions_with_books(conn)
    found = [{"name": name, "questions": [{"slug": slug, "text": texts[slug]}
                                          for slug in slugs if slug in texts]}
             for name, slugs in SITUATIONS.items()]
    return {"week": books_store.current_week(conn),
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
    return {name: [to_view(book) for book in books] for name, books in found.items()}


def to_view(book):
    return {"title": book["title"], "author": book["author"], "class_no": book["class_no"],
            "ais": len(book["models"]), "statuses": book["statuses"]}
