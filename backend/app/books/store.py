"""이번 주 질문과 추천 도서를 저장하고 찾는다."""


def save_books(conn, week, questions, books):
    with conn.transaction():
        conn.execute("DELETE FROM questions")
        conn.cursor().executemany("INSERT INTO questions VALUES (%(slug)s, %(text)s, %(category)s)",
                                  questions)
        conn.execute("DELETE FROM books")
        conn.cursor().executemany(
            "INSERT INTO books VALUES (%(title)s, %(author)s, %(class_no)s, %(isbns)s, %(models)s,"
            " %(questions)s, %(categories)s, %(week)s)", [book | {"week": week} for book in books])


def questions_with_books(conn):
    """이번 주 추천 도서가 한 권이라도 있는 질문. {slug: 질문 문구}"""
    rows = conn.execute("SELECT slug, text FROM questions"
                        " WHERE EXISTS (SELECT 1 FROM books WHERE slug = ANY(books.questions))")
    return {row["slug"]: row["text"] for row in rows}


def current_week(conn):
    return conn.execute("SELECT max(week) AS week FROM books").fetchone()["week"]


def books_of_questions(conn, slugs):
    return conn.execute("SELECT * FROM books WHERE questions && %s", (slugs,)).fetchall()


def books_of_same_category(conn, slugs):
    return conn.execute("SELECT * FROM books WHERE categories &&"
                        " (SELECT array_agg(category) FROM questions WHERE slug = ANY(%s))",
                        (slugs,)).fetchall()
