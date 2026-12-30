"""이름 하나를 정보나루 검색 결과와 비교해 어떤 책인지 확정한다.

검색 결과와 AI 답변은 2026-12-30에 실제로 받은 것을 줄인 것이다.
"""
from backend.app.books.matching import match


def doc(bookname, authors, isbn13, loan_count, vol="", class_no="813.7"):
    return {"bookname": bookname, "authors": authors, "isbn13": isbn13, "vol": vol,
            "class_no": class_no, "loan_count": str(loan_count), "bookImageURL": "",
            "bookDtlUrl": ""}


def isbn(number):
    """검증 숫자까지 맞는 시험용 ISBN."""
    digits = f"9780000000{number:02}"
    return digits + str(-sum(int(digit) * (3 if place % 2 else 1)
                             for place, digit in enumerate(digits)) % 10)


def library(**books):
    """정보나루 검색 대신 정해 둔 결과를 돌려준다. 없는 제목이면 빈 결과다."""
    return lambda title: books.get(title.replace(" ", "_"), [])


JEONG = doc("종의 기원 =정유정 장편소설 /The origin of species ", "지은이: 정유정", "9788956609959", 199589)
DARWIN = doc("종의 기원 :자연선택을 통한 종의 기원에 관하여", "지은이: 찰스 다윈 ;옮긴이: 장대익",
             "9791189198862", 15787, class_no="476.0162")


def test_제목이_같고_저자가_AI_답변에_나오면_확정한다():
    found = match("종의 기원", ["- **종의 기원 (정유정)**: 강한 서스펜스로 알려져 있습니다."],
                  library(종의_기원=[DARWIN, JEONG]))

    assert (found.status, found.author, found.isbns, found.class_no) == (
        "확정", "정유정", ["9788956609959"], "813.7")


def test_동명의_책이_여럿인데_저자_근거가_없으면_확인이_필요하다():
    found = match("종의 기원", ["《종의 기원》도 추천합니다."], library(종의_기원=[DARWIN, JEONG]))

    assert (found.status, found.isbns) == ("확인 필요", [])


def test_긴_제목은_저자가_한_명뿐이면_답변에_저자가_없어도_확정한다():
    kim = doc("너를 미워할 시간에 나를 사랑하기로 했다", "지은이: 윤서진", isbn(20), 100)

    found = match("너를 미워할 시간에 나를 사랑하기로 했다", [],
                  library(너를_미워할_시간에_나를_사랑하기로_했다=[kim]))

    assert (found.status, found.author) == ("확정", "윤서진")


def test_영상물은_책으로_확정하지_않는다():
    film = doc("퀵실버", "케빈 베이컨, 제이미 거츠 (출연), 토머스 마이클 도넬리 (감독)",
               "8809154154292", 22, class_no="")

    assert match("퀵실버", ["퀵실버 (케빈 베이컨)"], library(퀵실버=[film])).status == "확인 필요"


def test_뒷권만_있는_것을_첫_권으로_보지_않는다():
    first = doc("불편한 편의점 :김호연 장편소설 ", "지은이: 김호연", "9791161571188", 246773)
    second = doc("불편한 편의점 :김호연 장편소설", "지은이: 김호연", "9791161571379", 145621, vol="2")

    found = match("불편한 편의점", ["김호연 《불편한 편의점》"], library(불편한_편의점=[first, second]))

    assert found.isbns == ["9791161571188"]


def test_총서_번호는_권수로_보지_않는다():
    series = doc("아몬드 :손원평 장편소설 ", "지은이: 손원평", "9788936434267", 241604, vol="22")

    found = match("아몬드 (소설)", ["손원평 『아몬드』"], library(아몬드=[series]))

    assert found.isbns == ["9788936434267"]


def test_대출이_많은_판본_3개까지만_남긴다():
    docs = [doc("모순", "지은이: 양귀자", isbn(n), n) for n in range(1, 6)]

    found = match("모순", ["양귀자 『모순』"], library(모순=docs))

    assert found.isbns == [isbn(5), isbn(4), isbn(3)]


def test_영어_제목은_답변에_함께_나온_한국어_제목으로_찾는다():
    book = doc("팀의 다섯 가지 역기능", "패트릭 렌시오니", isbn(1), 10)
    answers = ["**《팀의 다섯 가지 역기능》(The Five Dysfunctions of a Team) - 패트릭 렌시오니**"]

    found = match("The Five Dysfunctions of a Team", answers, library(팀의_다섯_가지_역기능=[book]))

    assert (found.status, found.title) == ("확정", "팀의 다섯 가지 역기능")


def test_괄호_안의_한국어_제목으로_찾는다():
    book = doc("습관의 디테일", "BJ 포그 지음", isbn(2), 10)

    found = match("Tiny Habits (습관의 디테일)", ["습관의 디테일, BJ 포그"], library(습관의_디테일=[book]))

    assert found.status == "확정"


def test_부제가_다르면_본제목만_같은_다른_책으로_확정하지_않는다():
    homer = doc("오뒷세이아", "지은이: 호메로스 ;옮긴이: 천병희", "9788991290181", 5000, class_no="892.1")

    found = match("오뒷세이아: 흔들리는 인간에 대하여",
                  ["호메로스의 『오뒷세이아』가 고전입니다."], library(오뒷세이아=[homer]))

    assert found.status == "확인 필요"


def test_이름에_글이나_저가_들어간_저자를_자르지_않는다():
    book = doc("모든 주식을 소유하라 :시장과 시간이 검증한 투자의 원칙", "존 보글 지음 ;이은주 옮김", isbn(3), 10)

    found = match("모든 주식을 소유하라", ["존 보글 『모든 주식을 소유하라』"], library(모든_주식을_소유하라=[book]))

    assert found.author == "존 보글"


def test_띄어쓰기만_다른_저자는_같은_사람으로_본다():
    docs = [doc("데미안", "지은이: 헤르만 헤세 ;옮긴이: 전영애", isbn(4), 20),
            doc("데미안", "헤르만헤세 지음", isbn(5), 10)]

    found = match("데미안", ["헤르만 헤세 『데미안』"], library(데미안=docs))

    assert (found.author, found.isbns) == ("헤르만 헤세", [isbn(4), isbn(5)])


def test_제목_앞의_괄호_수식어가_있어도_찾는다():
    book = doc("(정재승의) 과학콘서트 :복잡한 세상, 명쾌한 과학 ", "정재승 지음", isbn(6), 10)

    found = match("정재승의 과학콘서트", ["정재승, 정재승의 과학콘서트"], library(정재승의_과학콘서트=[book]))
    short = match("과학콘서트", ["정재승 『과학콘서트』"], library(과학콘서트=[book]))

    assert (found.status, found.title) == ("확정", "정재승의 과학콘서트")
    assert short.status == "확정"


def test_한국어_제목을_모르는_영어_이름은_원서로_확정하지_않는다():
    original = doc("Long Walk to Freedom", "넬슨 만델라 (지은이)", isbn(7), 10)

    found = match("Long Walk to Freedom", ["Long Walk to Freedom (넬슨 만델라)"],
                  library(Long_Walk_to_Freedom=[original]))

    assert found.status == "확인 필요"


def test_원작을_각색한_만화나_어린이책은_판본에_넣지_않는다():
    novel = doc("전쟁과 평화", "지은이: 레프 톨스토이 ;옮긴이: 연진희", isbn(8), 10)
    comic = doc("(만화로 독파하는) 전쟁과 평화", "레프 톨스토이 지음", isbn(9), 999)
    retold = doc("전쟁과 평화", "원작: 레프 톨스토이 ;글: 홍길동", isbn(10), 999)

    found = match("전쟁과 평화", ["레프 톨스토이 『전쟁과 평화』"], library(전쟁과_평화=[comic, retold, novel]))

    assert found.isbns == [isbn(8)]


def test_화면에_쓸_제목에는_판본의_수식어를_붙이지_않는다():
    book = doc("(5천 년 역사가 단숨에 이해되는) 최소한의 한국사", "최태성 지음", isbn(11), 10)

    found = match("최소한의 한국사", ["최태성 『최소한의 한국사』"], library(최소한의_한국사=[book]))

    assert found.title == "최소한의 한국사"


def test_성만_적힌_저자를_같은_사람으로_본다():
    docs = [doc("멋진 신세계", "올더스 헉슬리 지음 ;안정효 옮김", isbn(12), 20),
            doc("멋진 신세계", "헉슬리 지음 ;이덕형 옮김", isbn(13), 10)]

    found = match("멋진 신세계", ["《멋진 신세계》 (올더스 헉슬리 지음)"], library(멋진_신세계=docs))

    assert (found.author, found.isbns) == ("올더스 헉슬리", [isbn(12), isbn(13)])


def test_글만_있는_판본이_있으면_삽화본은_넣지_않는다():
    novel = doc("오만과 편견", "지은이: 제인 오스틴 ;옮긴이: 류경희", isbn(14), 10)
    illustrated = doc("오만과 편견", "제인 오스틴 지음;최영란 그림", isbn(15), 999)
    answers = ["제인 오스틴 『오만과 편견』"]

    both = match("오만과 편견", answers, library(오만과_편견=[illustrated, novel]))
    only_illustrated = match("오만과 편견", answers, library(오만과_편견=[illustrated]))

    assert both.isbns == [isbn(14)]
    assert only_illustrated.isbns == [isbn(15)]


def test_저자_이름에_붙은_기호는_떼어_낸다():
    book = doc("수난이대", "[저자]: 하근찬... ;그림: 이은주", isbn(16), 10)

    assert match("수난이대", ["하근찬 「수난이대」"], library(수난이대=[book])).author == "하근찬"


def test_권수가_다른_형식으로_적힌_뒷권과_청소년판도_뺀다():
    first = doc("룬의 아이들 :전민희 장편 판타지", "지은이: 전민희", isbn(17), 10, vol="1")
    range_ = doc("룬의 아이들 :전민희 장편 판타지", "지은이: 전민희", isbn(18), 99, vol="제5 - 6권/")
    in_title = doc("룬의 아이들 - 윈터러 2 - 덫을 뚫고서, 폭풍 속에", "전민희 (지은이)", isbn(19), 99)
    teens = doc("(10대를 위한) 룬의 아이들", "전민희 지음", isbn(20), 99)

    found = match("룬의 아이들", ["전민희 『룬의 아이들』"],
                  library(룬의_아이들=[first, range_, in_title, teens]))

    assert found.isbns == [isbn(17)]


def test_검증_숫자가_틀린_ISBN은_판본에서_뺀다():
    """정보나루는 잘못된 ISBN의 대출 상태를 답하지 못해 "확인 못 함"이 된다."""
    right = doc("용의자 X의 헌신 ", "지은이: 히가시노 게이고", "9788972753698", 90, class_no="833.6")
    wrong = doc("용의자 X의 헌신 ", "지은이: 히가시노 게이고", "9788972753696", 100, class_no="833.6")

    found = match("용의자 X의 헌신", ["히가시노 게이고 《용의자 X의 헌신》"],
                  library(용의자_X의_헌신=[wrong, right]))

    assert found.isbns == ["9788972753698"]
