import type { Book, Comparison, RecommendedBook } from "./api";

export function findingOf({ libraries, books }: Comparison) {
  const rows = libraries.map(({ code, name }) => {
    const onLoan = books.filter((book) => book.statuses[code] === "대출 중").map((book) => book.title);
    const held = onLoan.length + books.filter((book) => book.statuses[code] === "대출 가능").length;
    return { name, held, percent: Math.round(onLoan.length / held * 100), onLoan };
  }).filter((row) => row.held).sort((one, other) => other.percent - one.percent);

  const ais = Math.max(...books.map((book) => book.ais));
  const most = books.filter((book) => book.ais === ais);
  const checks = most.flatMap((book) => Object.values(book.statuses)).filter((status) => status !== "확인 못 함");
  return {
    rows,
    top: { ais, books: most.length, checks: checks.length,
      available: checks.filter((status) => status === "대출 가능").length },
  };
}

/** 도서관을 고르기 전에 첫 도서관의 상태를 예시로 붙인다. */
export function withSample(books: RecommendedBook[], { libraries: [{ code }], books: compared }: Comparison): Book[] {
  return books.map((book) => {
    const status = compared.find((one) => one.title === book.title && one.author === book.author)?.statuses[code];
    return { ...book, statuses: status ? { [code]: status } as Book["statuses"] : {} };
  }).sort((one, other) => Number(other.statuses[code] === "대출 가능") - Number(one.statuses[code] === "대출 가능"));
}

export function dayBefore(date: string) {
  const day = new Date(`${date}T00:00:00Z`);
  day.setUTCDate(day.getUTCDate() - 1);
  return `${day.getUTCMonth() + 1}월 ${day.getUTCDate()}일`;
}
