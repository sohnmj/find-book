import type { Book } from "./api";

const has = (book: Book, ...wanted: string[]) =>
  Object.values(book.statuses).some((status) => wanted.includes(status));
const isHeld = (book: Book) => has(book, "대출 가능", "대출 중");

/** 결과 위에 보여 줄 문장. 확인하지 못한 책은 없다고 말하지 않는다. */
export function facts(books: Book[]): string[] {
  const checked = books.filter((book) => isHeld(book) || !has(book, "확인 못 함"));
  if (!checked.length) return [];
  const all = checked.length === books.length
    ? `AI들이 추천한 ${books.length}권 중`
    : `AI들이 추천한 책 중 확인한 ${checked.length}권에서`;
  const held = checked.filter(isHeld).length;
  return [
    held ? `${all} ${held}권이 내 도서관에 있어요.` : `${all} 내 도서관에 있는 책은 없어요.`,
    ...mostRecommended(books),
  ];
}

function mostRecommended(books: Book[]): string[] {
  const most = Math.max(...books.map((book) => book.ais));
  const top = books.filter((book) => book.ais === most);
  const isUnsure = (book: Book) => !has(book, "대출 가능") && has(book, "확인 못 함");
  if (top.length === books.length || top.some(isUnsure)) return [];
  const intro = `가장 많은 AI(${most}곳)가 추천한`;
  const available = top.filter((book) => has(book, "대출 가능")).length;
  if (top.length > 1) {
    return [available
      ? `${intro} ${top.length}권 중 ${available}권은 어제 기준으로 빌릴 수 있어요.`
      : `${intro} ${top.length}권은 어제 기준으로 모두 빌릴 수 없어요.`];
  }
  return [`${intro} 『${top[0].title}』, ` + (available ? "어제 기준으로 빌릴 수 있어요."
    : isHeld(top[0]) ? "어제 기준으로 대출 중이에요." : "내 도서관에는 없어요.")];
}
