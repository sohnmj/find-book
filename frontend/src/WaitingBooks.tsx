import { useEffect, useState } from "react";
import { getRecommendations, type Book, type Library, type Question, type ReadBook } from "./api";
import { isSame, questionsOf, stateOf } from "./waiting";

/** 대출 중이라 담아 둔 책이 돌아왔는지, 홈에 다시 올 때마다 확인한다. */
export function WaitingBooks({ waiting, libraries, questions, onPick, onRemove }: {
  waiting: ReadBook[]; libraries: Library[]; questions: Question[];
  onPick: (book: Book) => void; onRemove: (book: ReadBook) => void;
}) {
  const [found, setFound] = useState<Book[]>();
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let current = true;
    setFound(undefined);
    setFailed(false);
    (async () => {
      const books: Book[] = [];
      for (const slug of questionsOf(waiting, questions)) {
        if (!current) return;
        books.push(...(await getRecommendations([slug], libraries.map((library) => library.code), [])).books);
      }
      if (current) setFound(books);
    })().catch(() => current && setFailed(true));
    return () => { current = false; };
    // 책을 빼거나 담을 때는 다시 조회하지 않는다.
  }, [libraries]);

  const rows = waiting.map((book) => ({ book, now: found?.find((one) => isSame(one, book)) }));
  const back = rows.filter(({ now }) => now && stateOf(now) === "대출 가능");
  return (
    <section className="waiting-books" aria-labelledby="waiting" aria-live="polite">
      <h2 id="waiting">{failed ? "기다리는 책을 확인하지 못했어요"
        : !found ? `기다리는 책 ${waiting.length}권이 돌아왔는지 보고 있어요`
        : back.length ? <>기다리던 책 <b>{back.length}권</b>이 돌아왔어요</>
        : "기다리는 책이 아직 돌아오지 않았어요"}</h2>
      <p className="soft">{failed ? "잠시 뒤 새로고침해 주세요. 담아 둔 책은 그대로 있어요."
        : `${libraries.map((library) => library.name).join(", ")}의 어제 상태예요.`}</p>
      <ul>
        {rows.map(({ book, now }) => (
          <li key={`${book.title}/${book.author}`}>
            <span className="title">{book.title} <small>{book.author}
              {found && ` · ${now ? stateOf(now) : "이번 주 추천에서 빠져 확인하지 못했어요"}`}</small></span>
            {now && stateOf(now) === "대출 가능" && (
              <button type="button" className="outline" aria-label={`${book.title} 빌리러 가기`} onClick={() => onPick(now)}>빌리러 가기</button>
            )}
            <button type="button" className="text" aria-label={`${book.title} 그만 기다리기`} onClick={() => onRemove(book)}>빼기</button>
          </li>
        ))}
      </ul>
    </section>
  );
}
