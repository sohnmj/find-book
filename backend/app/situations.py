"""첫 화면의 상황과 연결된 GenRank 질문. 이름은 우리가 붙인 것이다(docs/PRD.md).

키는 페이지 주소(/s/easy/)다. 공유한 링크가 깨지지 않게 한 번 정하면 바꾸지 않는다.
"""

SITUATIONS = {
    "easy": ("책이랑 안 친해요", [
        "books-best-general-2"]),
    "thriller": ("푹 빠져 읽고 싶어요", [
        "books-thriller-best-general", "books-thriller-best-general-2",
        "books-thriller-best-general-3"]),
    "romance": ("설레고 싶어요", [
        "books-romance-best-general", "books-romance-best-general-2"]),
    "scifi": ("다른 세계로 떠나고 싶어요", [
        "sci-fi-books-newcomers-ko", "books-scifi-best-general", "books-scifi-best-general-2"]),
    "novel": ("좋은 소설을 읽고 싶어요", [
        "books-fiction-best-general", "books-fiction-best-general-4",
        "books-fiction-best-general-3"]),
    "habit": ("습관이나 삶을 바꾸고 싶어요", [
        "books-selfhelp-best-general-2", "books-selfhelp-best-general-3"]),
    "people": ("사람 관계가 고민이에요", [
        "books-selfhelp-best-general-5", "books-nonfiction-best-general-5"]),
    "money": ("돈과 경제를 알고 싶어요", [
        "books-selfhelp-best-general-4", "books-business-best-general",
        "books-business-best-general-4", "books-business-best-general-2"]),
    "culture": ("교양을 쌓고 싶어요", [
        "books-nonfiction-best-general-2", "books-nonfiction-best-general-3",
        "books-nonfiction-best-general"]),
}
