import type { Library, ReadBook } from "./api";

/** 빌리려고 담은 책. day는 대출 상태의 기준일, libraries는 그날 빌릴 수 있던 내 도서관이다. */
export type Picked = ReadBook & { day: string; libraries: Library[] };
export type Stop = { library: Library; books: Picked[] };

/** 적게 돌아다니도록, 남은 책을 가장 많이 빌릴 수 있는 도서관부터 묶는다. */
export function slip(picked: Picked[]): Stop[] {
  const stops: Stop[] = [];
  let left = picked;
  while (left.length) {
    const stop = left.flatMap((book) => book.libraries)
      .map((library) => ({ library, books: left.filter((book) => book.libraries.some((one) => one.code === library.code)) }))
      .reduce((best, one) => one.books.length > best.books.length ? one : best);
    stops.push(stop);
    left = left.filter((book) => !stop.books.includes(book));
  }
  return stops;
}

export function slipText(stops: Stop[]) {
  return ["이번 주말 빌릴 책", "",
    ...stops.flatMap(({ library, books }) => [
      `${library.name} (${books.length}권)`,
      ...(library.address ? [library.address] : []),
      ...books.map((book) => ["-", book.class_no, book.title, "/", book.author, `(${book.day} 기준)`].filter(Boolean).join(" ")),
      "",
    ]),
    "가기 전에 도서관 홈페이지에서 대출 상태를 한 번 더 확인하세요.",
  ].join("\n");
}

export const mapLink = ({ name, address }: Library) =>
  `https://map.kakao.com/link/search/${encodeURIComponent(address?.replace(/\s*\(.*$/, "") || name)}`;
