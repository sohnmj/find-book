import type { Book, Library, Status } from "./api";
import { stateOf } from "./waiting";

const STATUS_CLASS: Record<Status, string> = {
  "대출 가능": "available", "대출 중": "on-loan", "소장 안 함": "not-held", "확인 못 함": "unknown",
};

export function BookList({ books, libraries, onRead, isPicked, onPick, isWaiting, onWait }: {
  books: Book[];
  libraries: Library[];
  onRead?: (book: Book) => void;
  isPicked?: (book: Book) => boolean;
  onPick?: (book: Book) => void;
  isWaiting?: (book: Book) => boolean;
  onWait?: (book: Book) => void;
}) {
  return (
    <ol className="books">
      {books.map((book) => (
        <li key={`${book.title}/${book.author}`} className="book">
          <div className="spine" data-class={book.class_no[0]} aria-hidden>
            <span>{book.class_no || "—"}</span>
            <span>{book.author.slice(0, 1)}</span>
          </div>
          <div className="about">
            <h3>{book.title}</h3>
            <p>{book.author}</p>
            <p className="ais"><span className="votes" aria-hidden>{Array.from({ length: book.ais }, (_, n) => <i key={n} />)}</span>AI {book.ais}곳이 추천</p>
          </div>
          {onRead && <button type="button" className="read" onClick={() => onRead(book)}
            aria-label={`${book.title} 읽었어요`}>읽었어요</button>}
          <ul className="statuses">
            {libraries.filter((library) => book.statuses[library.code]).map((library) => (
              <li key={library.code}>
                <span className={`status ${STATUS_CLASS[book.statuses[library.code]]}`}>
                  {book.statuses[library.code]}
                </span>
                {library.homepage
                  ? <a href={library.homepage} target="_blank" rel="noreferrer">{library.name}</a>
                  : library.name}
              </li>
            ))}
          </ul>
          {onPick && isPicked && Object.values(book.statuses).includes("대출 가능") && (
            <button type="button" className="outline pick" aria-pressed={isPicked(book)} onClick={() => onPick(book)}
              aria-label={`${book.title} ${isPicked(book) ? "빌릴 책에 담았어요" : "빌리러 가기"}`}>{isPicked(book) ? "빌릴 책에 담았어요" : "빌리러 가기"}</button>
          )}
          {onWait && isWaiting && stateOf(book) === "대출 중" && (
            <button type="button" className="outline pick" aria-pressed={isWaiting(book)} onClick={() => onWait(book)}
              aria-label={`${book.title} ${isWaiting(book) ? "기다리는 중이에요" : "돌아오면 볼래요"}`}>{isWaiting(book) ? "기다리는 중이에요" : "돌아오면 볼래요"}</button>
          )}
        </li>
      ))}
    </ol>
  );
}
