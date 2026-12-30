"""이름을 정보나루의 책과 연결한다. 근거가 부족하면 확정하지 않고 검수로 보낸다."""
import re
from dataclasses import dataclass, field

CONFIRMED, EXCLUDED, NEEDS_CHECK = "확정", "제외", "확인 필요"
ROLES = re.compile(r"(?<![가-힣])(지은이|옮긴이|글쓴이|저자|그림|옮김|지음|엮은이|감수|원작|글|저|역)(?![가-힣])\s*[:：]?")
VIDEO = re.compile("출연|감독|연출|제작사")
ILLUSTRATED = re.compile("그림|그린이")  # 고전은 어린이용 삽화본이 대출 상위를 차지한다
ADAPTED_BY = re.compile("원작|원저")
ADAPTED_FOR = re.compile("만화|어린이|청소년|10대를 위한|초등|논술")
HANGUL = re.compile("[가-힣]")
LATIN = re.compile("[A-Za-z]")
UNIQUE_TITLE_LENGTH = 6  # 이보다 짧은 제목은 우연히 같은 책이 많다
MAX_EDITIONS = 3  # 정보나루 호출 한도 때문에 판본마다 모두 조회할 수 없다


@dataclass
class Match:
    name: str
    status: str
    reason: str
    title: str = ""
    author: str = ""
    class_no: str = ""
    isbns: list[str] = field(default_factory=list)


def match(name, answers, search):
    title = clean(name)
    if LATIN.search(title) and not HANGUL.search(title):
        title = korean_title(name, answers)  # 원서가 아니라 국내 번역본을 찾는다
    if title:
        docs = books_titled(title, search)
        texts = nearby_text(title, answers) + nearby_text(clean(name), answers)
        if author := most_mentioned_author(docs, texts):
            return confirm(name, "저자 일치", title, author, docs)
        writers = [authors(doc)[0] for doc in docs if authors(doc)]
        if (writers and len(squash(title)) >= UNIQUE_TITLE_LENGTH
                and all(same_person(writers[0], writer) for writer in writers)):
            return confirm(name, "같은 제목의 저자가 한 명", title, writers[0], docs)
    return Match(name, NEEDS_CHECK, "책을 확정할 근거가 부족함")


def books_titled(title, search):
    docs = [doc for doc in search(title)
            if same_title(doc, title) and is_isbn(doc["isbn13"]) and not VIDEO.search(doc["authors"])
            and not ADAPTED_BY.search(doc["authors"]) and not ADAPTED_FOR.search(doc["bookname"])]
    volumes = {volume(doc) for doc in docs}
    return [doc for doc in docs if not is_later_volume(volume(doc), volumes)]


def confirm(name, reason, title, author, docs):
    docs = [doc for doc in docs if written_by(doc, author)]
    docs = [doc for doc in docs if not ILLUSTRATED.search(doc["authors"])] or docs
    docs.sort(key=lambda doc: -int(doc["loan_count"]))
    class_no = next((doc["class_no"] for doc in docs if doc["class_no"]), "")
    return Match(name, CONFIRMED, reason, title, author, class_no,
                 [doc["isbn13"] for doc in docs[:MAX_EDITIONS]])


def is_isbn(text):
    """정보나루에는 검증 숫자가 틀린 ISBN이 섞여 있고, 그 ISBN으로는 대출 상태를 조회할 수 없다."""
    return bool(re.fullmatch(r"97[89]\d{10}", text)) and sum(
        int(digit) * (3 if place % 2 else 1) for place, digit in enumerate(text)) % 10 == 0


def written_by(doc, author):
    return any(same_person(author, other) for other in authors(doc))


def same_person(one, other):
    """"올더스 헉슬리"와 "헉슬리"처럼 성만 적힌 경우도 같은 사람으로 본다."""
    one, other = squash(one), squash(other)
    return one.endswith(other) or other.endswith(one)


def volume(doc):
    """vol에는 "2", "제5 - 6권/", "하", 총서 번호가 섞여 있고, 제목에만 권수가 있기도 하다."""
    explicit = re.match(r"제(\d+)", doc["vol"]) or re.search(r" (\d{1,2}) - ", doc["bookname"])
    if explicit:
        return "뒷권" if int(explicit.group(1)) > 1 else 1
    number = re.match(r"\d+", doc["vol"])
    return int(number.group()) if number else doc["vol"]


def is_later_volume(number, volumes):
    """총서 번호는 권수가 아니다. 바로 앞 권이 함께 검색될 때만 큰 수를 권수로 본다."""
    if isinstance(number, str):
        return number in ("중", "하", "뒷권")
    return number == 2 or number > 2 and number - 1 in volumes


def korean_title(name, answers):
    """영어 이름의 한국어 제목을 이름의 괄호나 AI 답변의 '한국어(영어)' 표기에서 찾는다."""
    if HANGUL.search(clean(name)):
        return None
    if inside := re.search(r"\(([^)]*[가-힣][^)]*)\)", name):
        return inside.group(1).strip()
    pattern = re.compile(r"[《『〈「*]([^《』》〉」*\n]{1,40}[가-힣][^《』》〉」*\n]{0,40})[》』〉」*]*\s*\(\s*"
                         + re.escape(clean(name)))
    return next((found.group(1).strip() for answer in answers
                 if (found := pattern.search(answer))), None)


def squash(text):
    return re.sub(r"[\W_]+", "", text).lower()


def clean(name):
    return re.sub(r"\s*\([^)]*\)", "", re.sub(r"[『』《》〈〉「」]", "", name)).strip()


def main_title(doc):
    """부제와 원제를 뗀다. 맨 앞의 괄호 수식어는 제목의 일부로 두고 괄호만 지운다."""
    bookname = re.sub(r"^\s*\(([^)]*)\)", r"\1", doc["bookname"])
    return re.split(r"\s[:=\-/]\s?|[:=(]", bookname)[0].strip(" .")


def same_title(doc, title):
    without_prefix = re.sub(r"^\s*\([^)]*\)", "", doc["bookname"])
    return squash(title) in {squash(doc["bookname"]), squash(main_title(doc)),
                             squash(main_title({"bookname": without_prefix}))}


def authors(doc):
    """옮긴이처럼 ; 뒤에 나오는 사람은 뺀다."""
    names = re.split(r"[,·/\[\]()]|\s{2,}", ROLES.sub("  ", doc["authors"].split(";")[0]))
    return [name.strip(" .:|") for name in names if len(squash(name)) >= 2]


def nearby_text(title, answers):
    """AI 답변에서 제목 앞뒤의 글. 저자는 대개 제목 바로 옆에 나온다."""
    return [squash(answer[max(0, found.start() - 45):found.end() + 70])
            for answer in answers for found in re.finditer(re.escape(title), answer)]


def most_mentioned_author(docs, texts):
    """같은 사람을 가리키는 이름을 묶고, 가장 많이 언급된 한 사람의 가장 긴 이름을 돌려준다."""
    people = []
    for name in sorted({name for doc in docs for name in authors(doc)}, key=lambda n: (-len(n), n)):
        same = next((person for person in people if same_person(person[0], name)), None)
        if same:
            same.append(name)
        else:
            people.append([name])
    counts = [sum(any(squash(name) in text for name in person) for text in texts)
              for person in people]
    best = max(counts, default=0)
    if not best or counts.count(best) > 1:
        return None
    return people[counts.index(best)][0]
