import { useEffect, useRef, useState, type MouseEvent } from "react";
import { getRecommendations, type Book, type Found, type Library, type Question, type ReadBook, type RecommendedBook } from "./api";
import { BookList } from "./BookList";
import { Bookshelf } from "./Bookshelf";
import { BorrowSlip } from "./BorrowSlip";
import { facts } from "./facts";
import { dayBefore, withSample } from "./comparison";
import { Finding } from "./Finding";
import { LibraryPicker } from "./LibraryPicker";
import { comparison, findPage, questionPath, shelfPage, situationPath, situations, week } from "./pages";
import { useSaved } from "./saved";
import type { Picked } from "./slip";
import { TownShelf } from "./TownShelf";
import { isSame } from "./waiting";
import { WaitingBooks } from "./WaitingBooks";

const genrank = (question: { slug: string }) => `https://www.genrank.com/ko-kr/q/${question.slug}`;

export function App({ initialPath }: { initialPath: string }) {
  const [page, setPage] = useState(() => findPage(initialPath));
  const { situation, questions } = page;
  const [libraries, setLibraries] = useSaved<Library[]>("libraries", []);
  const [picking, setPicking] = useState(false);
  const [read, setRead] = useSaved<ReadBook[]>("read", []);
  const [picked, setPicked] = useSaved<Picked[]>("picked", []);
  const [waiting, setWaiting] = useSaved<ReadBook[]>("waiting", []);
  const [found, setFound] = useState<Found>();
  const [problem, setProblem] = useState("");
  const [attempt, setAttempt] = useState(0);
  const [allSituations, setAllSituations] = useState(false);
  const main = useRef<HTMLElement>(null);

  useEffect(() => {
    const goBack = () => setPage(findPage(location.pathname));
    window.addEventListener("popstate", goBack);
    return () => window.removeEventListener("popstate", goBack);
  }, []);

  useEffect(() => {
    document.title = page.title;
    setAllSituations(false);
  }, [page]);

  useEffect(() => {
    // 옆으로 미는 책과 질문에서 고른 것이 보이게 한다. 글꼴이 늦게 오면 폭이 달라지므로 그때 다시 맞춘다.
    const showChosen = () => main.current?.querySelectorAll<HTMLElement>(".lying > [aria-current], .side .questions > :has([aria-current])")
      .forEach((chosen) => { chosen.parentElement!.scrollLeft = chosen.offsetLeft - 20; });
    showChosen();
    document.fonts.ready.then(showChosen);
  }, [page, allSituations]);

  useEffect(() => {
    if (!questions.length || !libraries.length) return;
    let current = true;
    setFound(undefined);
    setProblem("");
    getRecommendations(questions.map((question) => question.slug), libraries.map((library) => library.code), read)
      .then((body) => current && setFound(body))
      .catch((error: Error) => current && setProblem(error.message === "422"
        ? "질문이나 도서관 목록이 바뀌었어요. 새로고침한 뒤 다시 골라 주세요."
        : "추천을 불러오지 못했어요. 잠시 뒤 다시 시도해 주세요."));
    return () => { current = false; };
    // 읽은 책은 화면에서 바로 빼고, 다음에 고를 때 순서에 반영한다.
  }, [page, libraries, attempt]);

  /** 진짜 링크라서 새 탭으로 열 수 있고 검색엔진도 따라간다. 그냥 누르면 페이지를 새로 받지 않고 바꾼다. */
  const linkTo = (path: string, toTop = false) => ({
    href: path,
    "aria-current": page.path === path ? "page" as const : undefined,
    onClick(event: MouseEvent) {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      if (page.path !== path) history.pushState(null, "", path);
      setPage(findPage(path));
      if (toTop) requestAnimationFrame(() => window.scrollTo(0, 0));
    },
  });

  const unread = <T extends RecommendedBook>(books: T[]) =>
    books.filter((book) => !read.some((one) => isSame(one, book)));
  const unpick = (book: ReadBook) => setPicked(picked.filter((one) => !isSame(one, book)));
  const stopWaiting = (book: ReadBook) => setWaiting(waiting.filter((one) => !isSame(one, book)));
  const isWaiting = (book: ReadBook) => waiting.some((one) => isSame(one, book));
  const toggleWait = ({ title, author, class_no }: Book) => isWaiting({ title, author, class_no })
    ? stopWaiting({ title, author, class_no }) : setWaiting([...waiting, { title, author, class_no }]);
  const markRead = ({ title, author, class_no }: ReadBook) => {
    setRead([...read, { title, author, class_no }]);
    unpick({ title, author, class_no });
    stopWaiting({ title, author, class_no });
  };
  const isPicked = (book: ReadBook) => picked.some((one) => isSame(one, book));
  const togglePick = (book: Book) => isPicked(book) ? unpick(book) : setPicked([...picked, {
    title: book.title, author: book.author, class_no: book.class_no,
    day: dayBefore(new Date().toLocaleDateString("sv-SE")),
    libraries: libraries.filter((library) => book.statuses[library.code] === "대출 가능"),
  }]);
  const books = unread(found?.books ?? []);
  const alternatives = unread(found?.alternatives ?? []);
  const borrowable = books.filter((book) =>
    Object.values(book.statuses).includes("대출 가능")).length;
  const allUnknown = books.length > 0 && books.every((book) =>
    Object.values(book.statuses).every((status) => status === "확인 못 함"));
  // 도서관을 고르기 전에는 큰 도서관의 결과를 예시로, 대출 상태를 못 받았을 때는 추천 도서만 보여 준다.
  const onlyRecommended = !libraries.length || Boolean(problem);
  const sample = !libraries.length && comparison ? comparison : undefined;
  const withoutStatus = (books: RecommendedBook[]) => books.map((book) => ({ ...book, statuses: {} }));
  const recommended = sample ? withSample(unread(page.books), sample) : withoutStatus(unread(page.books));
  const sampleBorrowable = recommended.filter((book) => Object.values(book.statuses).includes("대출 가능")).length;
  const shown = sample ? sample.libraries.slice(0, 1) : libraries;
  const example = situations.find((one) => one.slug === "thriller") ?? situations[0];
  const toExample = linkTo(situationPath(example), true);

  const borrowing = picked.length > 0 && (
    <>
      <a className="primary to-slip" href="#slip">빌릴 책 {picked.length}권 보기</a>
      <BorrowSlip picked={picked} onRemove={unpick} />
    </>
  );
  const questionItem = (question: Question) => (
    <li key={question.slug}>
      <a {...linkTo(questionPath(question), !situation)}
        aria-current={questions.length === 1 && questions[0] === question ? "page" : undefined}>{question.text}</a>
      <a className="source" href={genrank(question)} target="_blank" rel="noreferrer"
        aria-label={`${question.text} GenRank 원문`}>GenRank</a>
    </li>
  );
  const allQuestions = (
    <details className="all-questions">
      <summary>AI에게 실제로 한 질문 {situations.reduce((sum, one) => sum + one.questions.length, 0)}개 모두 보기</summary>
      <p id="all-questions">질문마다 추천 도서 페이지가 따로 있어요. ({week} 측정 주)</p>
      {situations.map((one) => (
        <div key={one.slug}>
          <h3>{one.name}</h3>
          <ul className="questions">{one.questions.map(questionItem)}</ul>
        </div>
      ))}
    </details>
  );
  const libraryCard = (
    <section className="index-card" aria-labelledby="library">
      <div className="card-head">
        <h2 id="library">{situation || libraries.length ? "내 도서관" : "어느 도서관에서 빌릴까요?"}</h2>
        {(picking || libraries.length > 0) && (
          <button type="button" className="text" aria-expanded={picking}
            onClick={() => setPicking(!picking)}>{picking ? "닫기" : "바꾸기"}</button>
        )}
      </div>
      {picking
        ? <LibraryPicker chosen={libraries}
            onDone={(chosen) => { setLibraries(chosen); setPicking(false); }} />
        : libraries.length > 0
          ? <>
              <p>{libraries.map((library) => library.name).join(", ")}</p>
              {!situation && <p className="soft">위 책장에서 고르면 여기서 빌릴 수 있는 책부터 나와요.</p>}
            </>
          : <button type="button" className="primary" onClick={() => setPicking(true)}>내 도서관 고르기</button>}
    </section>
  );

  const footer = (
    <footer>
      <p>출처: <a href="https://www.genrank.com" target="_blank" rel="noreferrer">GenRank.com</a>
        {` (AI 추천, ${week} 측정 주)`},{" "}
        <a href="https://www.data4library.kr" target="_blank" rel="noreferrer">도서관 정보나루</a> (소장·대출 정보)</p>
      <p>상황 이름은 이 서비스가 붙였고, AI 2곳 이상이 말한 책만 보여 줍니다.
        추천한 AI 수는 이번 주 도서 질문 전체를 합쳐 셉니다.</p>
    </footer>
  );

  if (page === shelfPage) return (
    <>
      <header>
        <a className="brand" {...linkTo("/", true)}>AI가 추천한 책, 우리 동네 도서관에서</a>
        <h1>우리 동네 AI 책장</h1>
        <p>AI들이 추천한 책을 도서관 책장에 꽂아 보세요. 누가 빌려 간 책은 빈자리로 남아요.</p>
      </header>
      <main>
        <TownShelf comparison={comparison} week={week} libraries={libraries}
          onFirstLibrary={(library) => setLibraries([library])} />
        {allQuestions}
        <section>
          <a className="outline" {...linkTo("/", true)}>상황별로 빌릴 책 찾기</a>
        </section>
      </main>
      {footer}
    </>
  );

  return (
    <>
      <header>
        {situation ? (
          <a className="brand" {...linkTo("/", true)}>AI가 추천한 책, 우리 동네 도서관에서</a>
        ) : (
          <>
            <h1>AI가 추천한 책,<br />우리 동네 도서관에서 빌리기</h1>
            <p>이번 주말 뭘 빌릴까요? AI들이 추천한 책 중 내 도서관에서 빌릴 수 있는 책을 찾아 드려요.</p>
          </>
        )}
      </header>
      <main ref={main} className={situation && "found"}>
        <section className="stacks" aria-label="어떤 책을 찾으세요?">
          {situation ? (
            <>
              <div className="lying-row">
                <div className={allSituations ? "lying all" : "lying"}>
                  {situations.map((one) => (
                    <a key={one.slug} {...linkTo(situationPath(one), true)}
                      aria-current={one === situation ? "page" : undefined}><span>{one.name}</span></a>
                  ))}
                </div>
                <button type="button" aria-expanded={allSituations}
                  onClick={() => setAllSituations(!allSituations)}>{allSituations ? "접기" : `${situations.length}개 모두 보기`}</button>
              </div>
              <h1>{situation.name}</h1>
            </>
          ) : (
            <>
              <h2>나의 독서 취향 찾기</h2>
              <p>고민을 담은 책을 선택해 보세요</p>
              <Bookshelf situations={situations} week={week} questionItem={questionItem}
                booksLink={(one) => linkTo(situationPath(one), true)} />
            </>
          )}
        </section>

        {!situation && libraryCard}
        {!situation && waiting.length === 0 && (
          <p className="note">읽고 싶은 책이 대출 중이면 “돌아오면 볼래요”를 눌러 두세요. 다음에 올 때 돌아왔는지 여기서 먼저 알려 드려요.</p>
        )}
        {!situation && waiting.length > 0 && libraries.length > 0 && (
          <WaitingBooks waiting={waiting} libraries={libraries} questions={situations.flatMap((one) => one.questions)}
            onRemove={stopWaiting} onPick={(book) => { togglePick(book); stopWaiting(book); }} />
        )}
        {!situation && borrowing}
        {!situation && (
          <section className="to-shelf">
            <a className="outline" {...linkTo(shelfPage.path, true)}>우리 동네 책장은 몇 자리나 비었을까?</a>
          </section>
        )}
        {!situation && sample && (
          <details>
            <summary>예시: {shown[0].name}에서 찾으면 이렇게 나와요</summary>
            <p className="soft">“{example.name}”를 골랐을 때, {dayBefore(sample.checked_on)} 기준 결과예요.
              AI에게 한 질문은{" "}
              {example.questions.map((question, n) => (
                <span key={question.slug}>{n > 0 && ", "}
                  <a href={genrank(question)} target="_blank" rel="noreferrer">{question.text}</a>
                </span>
              ))} ({week} 측정 주)</p>
            <BookList books={withSample(example.books, sample).slice(0, 3)} libraries={shown} />
            <a className="primary" {...toExample}
              onClick={(event) => { setPicking(true); toExample.onClick(event); }}>내 도서관에서 찾아보기</a>
          </details>
        )}
        {!situation && comparison && <Finding comparison={comparison} week={week} />}

        {!situation && allQuestions}

        {situation && (
          <div className="side">
            {libraryCard}
            <section aria-labelledby="question">
              <h2 id="question" className="small">AI에게 실제로 한 질문 <small>{week} 측정 주</small></h2>
              <ul className="questions">
                {situation.questions.length > 1 && (
                  <li><a {...linkTo(situationPath(situation))}>{situation.questions.length}개 질문 모두</a></li>
                )}
                {situation.questions.map(questionItem)}
              </ul>
            </section>
          </div>
        )}

        {situation && (
          <section aria-labelledby="result" aria-live="polite">
            <div className="summary">
              {onlyRecommended ? (
                <>
                  <h2 id="result">{sampleBorrowable
                    ? <>AI들이 추천한 {recommended.length}권 중 <b>{sampleBorrowable}권</b>을 빌릴 수 있었어요</>
                    : <>AI들이 추천한 책 <b>{recommended.length}권</b></>}</h2>
                  {sample
                    ? <p>{shown[0].name}의 {dayBefore(sample.checked_on)} 상태를 예시로 보여 드려요. 내 도서관을 고르면 거기서 빌릴 수 있는 책부터 나와요.</p>
                    : !problem && <p>내 도서관을 고르면 거기서 빌릴 수 있는 책부터 나와요.</p>}
                </>
              ) : !found ? (
                <div className="searching">
                  <div className="searching-books" aria-hidden><span /><span /><span /><span /></div>
                  <div>
                    <h2 id="result">AI 추천 책을 찾고 있어요</h2>
                    <p>도서관마다 책이 있는지 확인하고 있어요. 처음 찾을 때는 몇 초 걸려요.</p>
                  </div>
                </div>
              ) : (
                <h2 id="result">{borrowable ? <>어제 기준으로 <b>{borrowable}권</b>을 빌릴 수 있어요</>
                  : allUnknown ? "지금은 대출 상태를 확인하지 못했어요"
                  : "어제 기준으로 빌릴 수 있는 책을 찾지 못했어요"}</h2>
              )}
              {!onlyRecommended && facts(books).map((fact) => <p key={fact}>{fact}</p>)}
            </div>
            {problem && <p className="notice" role="alert">{problem}{" "}
              <button type="button" className="text" onClick={() => setAttempt(attempt + 1)}>다시 시도</button></p>}
            {onlyRecommended && <BookList books={recommended} libraries={shown} onRead={markRead} />}
            {found && !onlyRecommended && (
              <>
                {alternatives.length > 0 && (
                  <>
                    <h3 className="group">대신 같은 분야에서 빌릴 수 있는 책</h3>
                    <BookList books={alternatives} libraries={libraries} onRead={markRead} isPicked={isPicked} onPick={togglePick} isWaiting={isWaiting} onWait={toggleWait} />
                    <h3 className="group">고른 질문의 추천 도서</h3>
                  </>
                )}
                <BookList books={books} libraries={libraries} onRead={markRead} isPicked={isPicked} onPick={togglePick} isWaiting={isWaiting} onWait={toggleWait} />
                <p className="note">대출 상태는 어제 기준이고, 많이 빌리는 판본 3개까지만 확인했어요.
                  가기 전에 도서관 홈페이지에서 한 번 더 확인하세요.</p>
              </>
            )}
          </section>
        )}

        {situation && borrowing}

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
      {footer}
    </>
  );
}
