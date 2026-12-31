import { useState } from "react";
import { mapLink, slip, slipText, type Picked } from "./slip";

export function BorrowSlip({ picked, onRemove }: { picked: Picked[]; onRemove: (book: Picked) => void }) {
  const [sent, setSent] = useState("");
  const stops = slip(picked);

  async function send() {
    const text = slipText(stops);
    try {
      if (navigator.share) {
        await navigator.share({ text });
        return;
      }
      await navigator.clipboard.writeText(text);
      setSent("쪽지를 복사했어요. 메모나 메신저에 붙여 넣으세요.");
    } catch (error) {
      // 공유 창을 그냥 닫은 것은 실패가 아니다.
      if ((error as Error).name !== "AbortError") setSent("쪽지를 보내지 못했어요. 화면을 캡처해 주세요.");
    }
  }

  return (
    <section className="slip" id="slip" aria-labelledby="slip-title">
      <h2 id="slip-title">이번 주말 빌릴 책</h2>
      {stops.map(({ library, books }) => (
        <div className="stop" key={library.code}>
          <h3>{library.name} <small>{books.length}권</small></h3>
          <ul>
            {books.map((book) => (
              <li key={`${book.title}/${book.author}`}>
                <span className="class-no">{book.class_no || "—"}</span>
                <span className="title">{book.title} <small>{book.author} · {book.day} 기준</small></span>
                <button type="button" className="text" aria-label={`${book.title} 빼기`} onClick={() => onRemove(book)}>빼기</button>
              </li>
            ))}
          </ul>
          <div className="go">
            <a className="primary" href={mapLink(library)} target="_blank" rel="noreferrer"
              aria-label={`${library.name} 길 찾기`}>길 찾기</a>
            {library.homepage && <a className="outline" href={library.homepage} target="_blank" rel="noreferrer"
              aria-label={`${library.name} 홈페이지에서 확인`}>홈페이지에서 확인</a>}
          </div>
        </div>
      ))}
      <button type="button" className="outline" onClick={send}>쪽지 보내기</button>
      <p className="note" role="status">{sent}</p>
      <p className="note">앞의 숫자는 분류번호예요. 책장 위치를 찾을 때 쓰고, 정확한 청구기호는 도서관에서 확인하세요. 이 브라우저에만 저장돼요.</p>
    </section>
  );
}
