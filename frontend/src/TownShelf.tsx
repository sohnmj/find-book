import { useEffect, useState } from "react";
import { getShelfPart, type Comparison, type Library } from "./api";
import { dayBefore, findingOf } from "./comparison";
import { LibraryPicker } from "./LibraryPicker";
import { sampleShelf, shelfOf, type ShelfBook } from "./shelf";
import { drawShelf } from "./shelfImage";

type Loaded = { library: string; checked_on: string; total: number; books: ShelfBook[] };

const titles = (books: ShelfBook[]) => books.map((book) => book.title).join(", ");

export function TownShelf({ comparison, week, libraries, onFirstLibrary }: {
  comparison: Comparison | null; week: string; libraries: Library[]; onFirstLibrary: (library: Library) => void;
}) {
  const [code, setCode] = useState("");
  const [picking, setPicking] = useState(false);
  const [loaded, setLoaded] = useState<Loaded>();
  const [problem, setProblem] = useState("");
  const [attempt, setAttempt] = useState(0);
  const [sent, setSent] = useState("");

  // 공유받은 주소에는 도서관이 적혀 있다. 없으면 저장해 둔 내 도서관을 연다.
  useEffect(() => setCode(new URLSearchParams(location.search).get("library") ?? libraries[0]?.code ?? ""), []);

  useEffect(() => {
    if (!code) return;
    let current = true;
    setLoaded(undefined);
    setProblem("");
    setSent("");
    (async () => {
      let books: ShelfBook[] = [], total = 1;
      while (current && books.length < total) {
        const part = await getShelfPart(code, books.length);
        if (!part.books.length) break;
        books = [...books, ...part.books];
        total = part.total;
        if (current) setLoaded({ ...part, books });
      }
    })().catch((error: Error) => current && setProblem(error.message === "429"
      ? "오늘 새로 열 수 있는 책장이 다 찼어요. 내일 다시 열어 주세요. 상황별로 책 찾기는 그대로 쓸 수 있어요."
      : error.message === "422" ? "없는 도서관이에요. 다시 골라 주세요."
      : "책장을 채우지 못했어요. 잠시 뒤 다시 시도해 주세요."));
    return () => { current = false; };
  }, [code, attempt]);

  function choose(library: Library) {
    history.replaceState(null, "", `/shelf/?library=${encodeURIComponent(library.code)}`);
    setPicking(false);
    setCode(library.code);
  }

  const sample = !code && comparison
    ? { library: comparison.libraries[0].name, checked_on: comparison.checked_on, total: comparison.books.length, books: sampleShelf(comparison) }
    : undefined;
  const shown = loaded ?? sample;
  const done = shown && shown.books.length >= shown.total;
  const shelf = shown && shelfOf(shown.books);
  const day = shown ? dayBefore(shown.checked_on) : "";
  const big = comparison ? findingOf(comparison).rows : [];

  async function share() {
    if (!shown || !shelf || shelf.percent === undefined) return;
    setSent("");
    try {
      const blob = await drawShelf({ library: shown.library, percent: shelf.percent, held: shelf.held, gone: shelf.gone, day });
      const file = new File([blob], "ai-shelf.png", { type: "image/png" });
      if (navigator.canShare?.({ files: [file] })) {
        await navigator.share({ files: [file], text: `${shown.library} AI 추천 책 ${shelf.percent}%가 대출 중! 우리 동네 책장 만들기: ${location.origin}/shelf/` });
        return;
      }
      const link = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: file.name });
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 10_000);
      setSent("책장 그림을 저장했어요.");
    } catch (error) {
      // 공유 창을 그냥 닫은 것은 실패가 아니다.
      if ((error as Error).name !== "AbortError") setSent("그림을 만들지 못했어요. 화면을 캡처해 주세요.");
    }
  }

  return (
    <>
      <section className="index-card" aria-labelledby="which">
        <div className="card-head">
          <h2 id="which">어느 도서관의 책장을 볼까요?</h2>
          {picking && <button type="button" className="text" onClick={() => setPicking(false)}>닫기</button>}
        </div>
        {picking
          ? <LibraryPicker chosen={[]} max={1} onDone={([library]) => {
              if (!libraries.length) onFirstLibrary(library);
              choose(library);
            }} />
          : <div className="which">
              {libraries.map((library) => (
                <button type="button" className="outline" key={library.code} aria-pressed={library.code === code}
                  onClick={() => choose(library)}>{library.name}</button>
              ))}
              <button type="button" className={libraries.length ? "text" : "primary"} onClick={() => setPicking(true)}>
                {libraries.length ? "다른 도서관 고르기" : "우리 동네 도서관 고르기"}</button>
            </div>}
      </section>

      {problem && <p className="notice" role="alert">{problem}{" "}
        <button type="button" className="text" onClick={() => setAttempt(attempt + 1)}>다시 시도</button></p>}

      {code && !loaded && !problem && <p className="soft shelf-wait" role="status">책장을 여는 중이에요.</p>}
      {shown && shelf && (
        <section className="town" aria-labelledby="town">
          {sample && <p className="tag">예시</p>}
          <h2 id="town" aria-live="polite">{!done ? `${shown.library}에 책을 꽂고 있어요`
            : shelf.percent !== undefined ? <>{shown.library}, AI 추천 책의 <span className="keep"><b>{shelf.percent}%</b>가</span> 대출 중이에요</>
            : shelf.maybeClosed ? `${shown.library}, 빌릴 수 없는 책이 유난히 많아요`
            : shelf.held.length ? "확인하지 못한 책이 많아 비율을 셀 수 없어요"
            : shelf.unknown.length ? "지금은 대출 상태를 확인하지 못했어요"
            : `${shown.library}에서는 AI 추천 책을 찾지 못했어요`}</h2>
          <p className="soft">{done
            ? `${day} 기준, 소장한 ${shelf.held.length}권 중 ${shelf.gone.length}권${shelf.maybeClosed
              ? "을 빌릴 수 없어요. 휴관 중일 수 있으니 가기 전에 도서관에 확인해 보세요." : "이 나갔어요."}`
            : `추천 도서 ${shown.total}권 중 ${shown.books.length}권을 확인했어요. 처음 여는 책장은 40초쯤 걸려요.`}</p>
          <div className="town-shelf" aria-hidden>
            {shelf.held.map((book) => (
              <i key={`${book.title}/${book.author}`} className={book.status === "대출 중" ? "gone" : undefined}
                style={{ height: 28 + Math.min(book.ais, 8) * 5 }} title={book.title} />
            ))}
          </div>
          <p className="note">빈자리는 {done && shelf.maybeClosed ? "빌릴 수 없는" : "대출 중인"} 책이고, 키가 큰 책일수록 많은 AI가 추천했어요.</p>

          {done && (
            <>
              {shelf.waiting.length > 0 && (
                <p className="waiting">AI {shelf.waiting[0].ais}곳이 추천했는데 아직 서가에 남은 책:{" "}
                  <b>{shelf.waiting.slice(0, 3).map((book) => `『${book.title}』`).join(", ")}</b>
                  {shelf.waiting.length > 3 && ` 외 ${shelf.waiting.length - 3}권`}</p>
              )}
              {!sample && shelf.percent !== undefined && big.length > 1 && (
                <p className="soft">큰 도서관 {big.length}곳은 {big[big.length - 1].percent}~{big[0].percent}%예요.</p>
              )}
              {!sample && shelf.percent !== undefined && (
                <button type="button" className="primary" onClick={share}>책장 그림 공유하기</button>
              )}
              <p className="note" role="status">{sent}</p>
              <details>
                <summary>어떤 책인가요?</summary>
                {shelf.gone.length > 0 && <p><b>{shelf.maybeClosed ? "빌릴 수 없는 책" : "대출 중"} {shelf.gone.length}권:</b> {titles(shelf.gone)}</p>}
                {shelf.here.length > 0 && <p><b>서가에 있는 책 {shelf.here.length}권:</b> {titles(shelf.here)}</p>}
                {shelf.notHeld.length > 0 && <p><b>소장하지 않은 책 {shelf.notHeld.length}권:</b> {titles(shelf.notHeld)}</p>}
                {shelf.unknown.length > 0 && <p><b>확인 못 한 책 {shelf.unknown.length}권:</b> {titles(shelf.unknown)}</p>}
                <p>GenRank.com {week} 측정 주에 <a href="#all-questions">AI에게 한 질문</a>에서 2곳 이상이 추천한 책 {shown.total}권을 조회했어요. 대출 상태는 도서관 정보나루의
                  전날 기준이고, 책마다 많이 빌리는 판본 3개까지만 봤어요. 하루치 결과라 내일은 다를 수 있어요.</p>
              </details>
            </>
          )}
        </section>
      )}
    </>
  );
}
