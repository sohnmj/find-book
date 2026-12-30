"""GenRank 답변에서 AI 2곳 이상이 말한 이름을 고른다."""
from backend.app.books.names import recommended_names


def answer(model, *names, status="ok"):
    entities = [{"id": f"id-{name}", "name": name, "rank": i, "role": "answer"}
                for i, name in enumerate(names, 1)]
    return {"model_id": model, "status": status, "response_text": "", "entities": entities}


def result(slug, *answers, category="content-books-fiction"):
    return {"question": {"slug": slug, "categories": [category]}, "responses": list(answers)}


def test_AI_2곳_이상이_말한_이름만_고른다():
    results = [result("q1", answer("claude", "모순", "토지"), answer("gemini", "모순"))]

    assert [name.name for name in recommended_names(results)] == ["모순"]


def test_서로_다른_질문에서_한_번씩_말해도_2곳으로_센다():
    results = [result("q1", answer("claude", "모순")), result("q2", answer("gemini", "모순"))]

    [name] = recommended_names(results)

    assert name.models == {"claude", "gemini"}
    assert name.questions == {"q1", "q2"}


def test_같은_AI가_여러_질문에서_말하면_1곳으로_센다():
    results = [result("q1", answer("claude", "모순")), result("q2", answer("claude", "모순"))]

    assert recommended_names(results) == []


def test_질문이_속한_도서_분야를_함께_남긴다():
    results = [result("q1", answer("claude", "모순"), answer("gemini", "모순"),
                      category="content-books-fiction")]

    [name] = recommended_names(results)

    assert name.categories == {"content-books-fiction"}
