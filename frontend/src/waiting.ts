import type { Book, Question, ReadBook, Status } from "./api";

export const isSame = (one: ReadBook, other: ReadBook) =>
  one.title === other.title && one.author === other.author;

/** 기다리는 책을 다시 조회할 질문. 조회를 줄이려고 많이 겹치는 질문부터 고른다. */
export function questionsOf(waiting: ReadBook[], questions: Question[]): string[] {
  const slugs: string[] = [];
  let left = waiting;
  const covered = (question: Question) => left.filter((one) => question.books.some((book) => isSame(one, book)));
  while (left.length && questions.length) {
    const best = questions.reduce((best, one) => covered(one).length > covered(best).length ? one : best);
    const books = covered(best);
    if (!books.length) break;
    slugs.push(best.slug);
    left = left.filter((book) => !books.includes(book));
  }
  return slugs;
}

const ORDER: Status[] = ["대출 가능", "대출 중", "확인 못 함", "소장 안 함"];

/** 도서관 여러 곳의 상태를 하나로 줄인다. */
export const stateOf = ({ statuses }: Book): Status =>
  ORDER.find((status) => Object.values(statuses).includes(status)) ?? "확인 못 함";
