import type { Comparison, Question, RecommendedBook, Situation } from "./api";
import data from "./data.json";

export const SITE = "https://find-book-c5rd.onrender.com";
export const week: string = data.week;
export const situations: Situation[] = data.situations;

/** 서버가 아직 견주지 못했으면 없다. */
export const comparison = data.comparison as Comparison | null;

export type Page = {
  path: string;
  title: string;
  description: string;
  image: string;
  situation?: Situation;
  questions: Question[];
  books: RecommendedBook[];
};

export const situationPath = (situation: Situation) => `/s/${situation.slug}/`;
export const questionPath = (question: Question) => `/q/${question.slug}/`;

const describe = (books: RecommendedBook[]) =>
  `${books.slice(0, 3).map((book) => `『${book.title}』`).join(", ")}${books.length > 3 ? " 등" : ""}`
  + ` AI 2곳 이상이 추천한 책 ${books.length}권입니다. 내 도서관에서 빌릴 수 있는지 가기 전에 확인하세요. (${week} 측정 주)`;

const home: Page = {
  path: "/", image: "home",
  title: "AI가 추천한 책, 우리 동네 도서관에서",
  description: "이번 주말 도서관에서 뭘 빌릴지 고민이라면, AI들이 추천한 책 중 내 도서관에서 빌릴 수 있는 책을 가기 전에 찾아보세요.",
  questions: [], books: [],
};

export const shelfPage: Page = {
  path: "/shelf/", image: "shelf",
  title: "우리 동네 AI 책장: AI가 추천한 책, 몇 권이나 빌려 갔을까",
  description: "AI들이 추천한 책을 우리 동네 도서관 책장에 꽂아 보세요. 대출 중인 책은 빈자리로 남고, 완성된 책장은 그림으로 공유할 수 있어요.",
  questions: [], books: [],
};

export const pages: Page[] = [home, shelfPage, ...situations.flatMap((situation) => [
  {
    path: situationPath(situation), image: situation.slug, situation, questions: situation.questions, books: situation.books,
    title: `${situation.name}: AI들이 추천한 책 ${situation.books.length}권`,
    description: describe(situation.books),
  },
  ...situation.questions.map((question) => ({
    path: questionPath(question), image: situation.slug, situation, questions: [question], books: question.books,
    title: `“${question.text}” AI들이 추천한 책 ${question.books.length}권`,
    description: describe(question.books),
  })),
])];

export const findPage = (path: string) =>
  pages.find((page) => page.path === path.replace(/\/?$/, "/")) ?? home;
