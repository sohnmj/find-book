import type { Comparison, Status } from "./api";

export type ShelfBook = { title: string; author: string; ais: number; status: Status };

const MAX_UNKNOWN = 0.05; // 확인하지 못한 책이 이보다 많으면 비율을 믿을 수 없다

/** 책장에는 소장한 책만 꽂는다. 대출 중인 책은 빈자리다. */
export function shelfOf(books: ShelfBook[]) {
  const by = (status: Status) => books.filter((book) => book.status === status);
  const gone = by("대출 중"), here = by("대출 가능"), unknown = by("확인 못 함");
  const held = books.filter((book) => gone.includes(book) || here.includes(book));
  const most = Math.max(...here.map((book) => book.ais));
  return {
    held, gone, here, unknown, notHeld: by("소장 안 함"),
    waiting: here.filter((book) => book.ais === most),
    percent: held.length && unknown.length <= books.length * MAX_UNKNOWN
      ? Math.round(gone.length / held.length * 100) : undefined,
  };
}

/** 도서관을 고르기 전에 보여 줄 예시. 하루 한 번 조회해 둔 첫 도서관이다. */
export function sampleShelf({ libraries: [{ code }], books }: Comparison): ShelfBook[] {
  return books.map(({ title, author, ais, statuses }) => ({ title, author, ais, status: statuses[code] }))
    .sort((one, other) => other.ais - one.ais || one.title.localeCompare(other.title, "ko"));
}
