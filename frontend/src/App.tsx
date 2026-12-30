import { useEffect, useRef, useState } from "react";
import { getRecommendations, getSituations, type Found, type Library, type ReadBook, type Situation } from "./api";
import { BookList } from "./BookList";
import { facts } from "./facts";
import { LibraryPicker } from "./LibraryPicker";
import { useSaved } from "./saved";

const isSame = (one: ReadBook, other: ReadBook) =>
  one.title === other.title && one.author === other.author;

export function App() {
  const [week, setWeek] = useState<string | null>(null);
  const [situations, setSituations] = useState<Situation[]>([]);
  const [failed, setFailed] = useState(false);
  const [situation, setSituation] = useState<Situation>();
  const [slugs, setSlugs] = useState<string[]>([]);
  const [libraries, setLibraries] = useSaved<Library[]>("libraries", []);
  const [picking, setPicking] = useState(libraries.length === 0);
  const [read, setRead] = useSaved<ReadBook[]>("read", []);
  const [found, setFound] = useState<Found>();
  const [problem, setProblem] = useState("");
  const [attempt, setAttempt] = useState(0);
  const next = useRef<HTMLDivElement>(null);

  useEffect(() => {
    getSituations()
      .then((body) => { setWeek(body.week); setSituations(body.situations); })
      .catch(() => setFailed(true));
  }, []);

  useEffect(() => {
    if (!slugs.length || !libraries.length) return;
    let current = true;
    setFound(undefined);
    setProblem("");
    getRecommendations(slugs, libraries.map((library) => library.code), read)
      .then((body) => current && setFound(body))
      .catch((error: Error) => current && setProblem(error.message === "422"
        ? "질문이나 도서관 목록이 바뀌었어요. 새로고침한 뒤 다시 골라 주세요."
        : "추천을 불러오지 못했어요. 잠시 뒤 다시 시도해 주세요."));
    return () => { current = false; };
    // 읽은 책은 화면에서 바로 빼고, 다음에 고를 때 순서에 반영한다.
  }, [slugs, libraries, attempt]);

  function choose(chosen: Situation) {
    setSituation(chosen);
    setSlugs(chosen.questions.map((question) => question.slug));
    requestAnimationFrame(() => next.current?.scrollIntoView({ behavior: "smooth" }));
  }

  const unread = (books: Found["books"]) =>
    books.filter((book) => !read.some((one) => isSame(one, book)));
  const markRead = ({ title, author, class_no }: ReadBook) =>
    setRead([...read, { title, author, class_no }]);
  const books = unread(found?.books ?? []);
  const alternatives = unread(found?.alternatives ?? []);
  const borrowable = books.filter((book) =>
    Object.values(book.statuses).includes("대출 가능")).length;
  const allUnknown = books.length > 0 && books.every((book) =>
    Object.values(book.statuses).every((status) => status === "확인 못 함"));
  const asked = situation?.questions.filter((question) => slugs.includes(question.slug)) ?? [];

  return (
    <>
      <header>
        <h1>AI가 추천한 책,<br />우리 동네 도서관에서 빌리기</h1>
        <p>이번 주말 도서관에서 뭘 빌릴지 고민이라면, AI들이 추천한 책 중 내 도서관에서 빌릴 수 있는 책을 가기 전에 찾아보세요.</p>
      </header>
      <main>
        <section className="stacks" aria-labelledby="situation">
          <h2 id="situation">어떤 책을 찾으세요?</h2>
          {failed && <p className="notice" role="alert">질문을 불러오지 못했어요. 새로고침해 주세요.</p>}
          <div className="bookcase">
            {situations.map((one) => (
              <button type="button" key={one.name} aria-pressed={one.name === situation?.name}
                onClick={() => choose(one)}>
                <span className="name">{one.name}</span>
                <span className="label">질문 <b>{one.questions.length}개</b></span>
              </button>
            ))}
          </div>
        </section>

        <div ref={next} />
        {situation && situation.questions.length > 1 && (
          <section aria-labelledby="question">
            <h2 id="question">조금 더 좁혀 볼까요?</h2>
            <div className="questions">
              <button type="button" aria-pressed={slugs.length > 1}
                onClick={() => setSlugs(situation.questions.map((question) => question.slug))}>전부</button>
              {situation.questions.map((question) => (
                <button type="button" key={question.slug}
                  aria-pressed={slugs.length === 1 && slugs[0] === question.slug}
                  onClick={() => setSlugs([question.slug])}>{question.text}</button>
              ))}
            </div>
          </section>
        )}

        <section className="index-card" aria-labelledby="library">
          <h2 id="library">내 도서관</h2>
          {picking
            ? <LibraryPicker chosen={libraries}
                onDone={(chosen) => { setLibraries(chosen); setPicking(false); }} />
            : <p className="my-libraries">
                {libraries.map((library) => library.name).join(", ")}
                <button type="button" className="text" onClick={() => setPicking(true)}>바꾸기</button>
              </p>}
        </section>

        {situation && !picking && (
          <section aria-labelledby="result" aria-live="polite">
            <div className="summary">
              {!found && !problem ? (
                <div className="searching">
                  <div className="searching-books" aria-hidden><span /><span /><span /><span /></div>
                  <div>
                    <h2 id="result">AI 추천 책을 찾고 있어요</h2>
                    <p>도서관마다 책이 있는지 확인하고 있어요. 처음 찾을 때는 몇 초 걸려요.</p>
                  </div>
                </div>
              ) : (
                <h2 id="result">{!found ? "추천 도서"
                  : borrowable ? <>어제 기준으로 <b>{borrowable}권</b>을 빌릴 수 있어요</>
                  : allUnknown ? "지금은 대출 상태를 확인하지 못했어요"
                  : "어제 기준으로 빌릴 수 있는 책을 찾지 못했어요"}</h2>
              )}
              {facts(books).map((fact) => <p className="fact" key={fact}>{fact}</p>)}
              <h3>AI에게 실제로 한 질문</h3>
              <ul className="asked">
                {asked.map((question) => (
                  <li key={question.slug}>
                    <a href={`https://www.genrank.com/ko-kr/q/${question.slug}`} target="_blank" rel="noreferrer">
                      <span aria-hidden>Q</span><span>{question.text}</span>
                    </a>
                  </li>
                ))}
              </ul>
            </div>
            {problem && <p className="notice" role="alert">{problem}{" "}
              <button type="button" className="text" onClick={() => setAttempt(attempt + 1)}>다시 시도</button></p>}
            {found && (
              <>
                {alternatives.length > 0 && (
                  <>
                    <h3 className="group">대신 같은 분야에서 빌릴 수 있는 책</h3>
                    <BookList books={alternatives} libraries={libraries} onRead={markRead} />
                    <h3 className="group">고른 질문의 추천 도서</h3>
                  </>
                )}
                <BookList books={books} libraries={libraries} onRead={markRead} />
                <p className="note">대출 상태는 어제 기준이고, 많이 빌리는 판본 3개까지만 확인했어요.
                  가기 전에 도서관 홈페이지에서 한 번 더 확인하세요.</p>
              </>
            )}
          </section>
        )}

        {read.length > 0 && (
          <details>
            <summary>읽은 책 {read.length}권</summary>
            <p>추천에서 빼고, 비슷한 분류의 책을 먼저 보여 드려요. 이 브라우저에만 저장돼요.</p>
            <ul>
              {read.map((book) => (
                <li key={`${book.title}/${book.author}`}>
                  {book.title}
                  <button type="button" className="text" aria-label={`${book.title} 되돌리기`}
                    onClick={() => setRead(read.filter((one) => !isSame(one, book)))}>되돌리기</button>
                </li>
              ))}
            </ul>
          </details>
        )}
      </main>
      <footer>
        <p>출처: <a href="https://www.genrank.com" target="_blank" rel="noreferrer">GenRank.com</a>
          {week ? ` (AI 추천, ${week} 측정 주)` : " (AI 추천)"},{" "}
          <a href="https://www.data4library.kr" target="_blank" rel="noreferrer">도서관 정보나루</a> (소장·대출 정보)</p>
        <p>상황 이름은 이 서비스가 붙였고, AI 2곳 이상이 말한 책만 보여 줍니다.
          추천한 AI 수는 이번 주 도서 질문 전체를 합쳐 셉니다.</p>
      </footer>
    </>
  );
}
