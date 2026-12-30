"""사람의 검수 결과를 자동 연결보다 먼저 적용한다."""
from backend.app.books.names import Name
from backend.app.books.review import recommended_books, resolve, rows_to_check

MOSUN = {"bookname": "모순 :양귀자 장편소설", "authors": "지은이: 양귀자", "isbn13": "9788998441012",
         "vol": "", "class_no": "813.7", "loan_count": "100", "bookImageURL": "", "bookDtlUrl": ""}


def row(name, decision, title="", author="", note=""):
    return {"이름": name, "판정": decision, "제목": title, "저자": author, "메모": note}


def search(title):
    return [MOSUN] if title == "모순" else []


def test_검수에서_제외한_이름은_자동으로_연결되더라도_제외한다():
    [found] = resolve(["모순"], ["양귀자 『모순』"], search, [row("모순", "제외")])

    assert found.status == "제외"


def test_검수에서_정한_제목과_저자로_확정한다():
    [found] = resolve(["Contradiction"], [], search,
                      [row("Contradiction", "확정", "모순", "양귀자")])

    assert (found.status, found.isbns) == ("확정", ["9788998441012"])


def test_검수에서_정한_책을_정보나루에서_못_찾으면_확인이_필요하다():
    [found] = resolve(["모순"], [], search, [row("모순", "확정", "모순", "다른 사람")])

    assert found.status == "확인 필요"


def test_검수하지_않은_이름은_자동으로_연결한다():
    [found] = resolve(["모순"], ["양귀자 『모순』"], search, [])

    assert found.status == "확정"


def test_아직_검수표에_없는_확인_필요_이름만_새_행으로_만든다():
    review = [row("나태주", "확인 필요")]
    found = resolve(["모순", "나태주", "알라딘"], ["양귀자 『모순』"], search, review)

    assert [new["이름"] for new in rows_to_check(found, review)] == ["알라딘"]


def test_같은_책을_가리키는_두_이름은_한_권으로_합친다():
    names = [Name("모순", models={"claude"}, questions={"q1"}, categories={"소설"}),
             Name("Contradiction", models={"gemini"}, questions={"q2"}, categories={"소설"})]
    matches = resolve(["모순", "Contradiction"], ["양귀자 『모순』"], search,
                      [row("Contradiction", "확정", "모순", "양귀자")])

    [book] = recommended_books(names, matches)

    assert (book["title"], book["models"], book["questions"]) == (
        "모순", ["claude", "gemini"], ["q1", "q2"])
