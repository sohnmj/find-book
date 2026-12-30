import type { Book, Library, Status } from "./api";

const STATUS_CLASS: Record<Status, string> = {
  "대출 가능": "available", "대출 중": "on-loan", "소장 안 함": "not-held", "확인 못 함": "unknown",
};

export function BookList({ books, libraries, onRead }: {
  books: Book[];
  libraries: Library[];
  onRead?: (book: Book) => void;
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
            <p className="ais"><span className="stars" aria-hidden>{"★".repeat(book.ais)}</span> AI {book.ais}곳이 추천</p>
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
          </div>
          {onRead && <button type="button" className="read" onClick={() => onRead(book)}
            aria-label={`${book.title} 읽었어요`}>읽었어요</button>}
        </li>
      ))}
    </ol>
  );
}
