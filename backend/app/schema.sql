CREATE TABLE IF NOT EXISTS libraries (
    code     text PRIMARY KEY,
    name     text NOT NULL,
    sido     text NOT NULL,
    sigungu  text NOT NULL,
    address  text NOT NULL,
    homepage text NOT NULL  -- 없으면 빈 문자열
);

-- 성공한 조회만 저장한다. 실패를 저장하면 하루 종일 "확인 못 함"으로 남는다.
CREATE TABLE IF NOT EXISTS loan_checks (
    library_code   text NOT NULL,
    isbn           text NOT NULL,
    checked_on     date NOT NULL,
    has_book       boolean NOT NULL,
    loan_available boolean NOT NULL,
    PRIMARY KEY (library_code, isbn)
);

-- 이번 주 추천 도서
CREATE TABLE IF NOT EXISTS books (
    title      text NOT NULL,
    author     text NOT NULL,
    class_no   text NOT NULL,  -- 모르면 빈 문자열
    isbns      text[] NOT NULL,  -- 대출이 많은 판본부터 3개까지
    models     text[] NOT NULL,
    questions  text[] NOT NULL,
    categories text[] NOT NULL,
    week       date NOT NULL,
    PRIMARY KEY (title, author)
);

-- 큰 도서관들의 추천 도서 대출 상태. 화면의 예시와 "이번 주 발견"에 쓴다
CREATE TABLE IF NOT EXISTS comparisons (
    checked_on date PRIMARY KEY,
    body       jsonb NOT NULL
);

-- 오늘 AI 책장을 연 도서관. 하루에 새로 여는 수를 제한한다
CREATE TABLE IF NOT EXISTS shelves (
    library_code text PRIMARY KEY,
    opened_on    date NOT NULL
);

-- 이번 주에 답을 받은 GenRank 질문
CREATE TABLE IF NOT EXISTS questions (
    slug     text PRIMARY KEY,
    text     text NOT NULL,
    category text NOT NULL
);
