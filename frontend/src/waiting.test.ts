import assert from "node:assert/strict";
import { test } from "node:test";
import type { Book, Status } from "./api.ts";
import { questionsOf, stateOf } from "./waiting.ts";

const book = (title: string, author = "저자") => ({ title, author, class_no: "", ais: 2 });
const question = (slug: string, ...titles: string[]) => ({ slug, text: slug, books: titles.map((title) => book(title)) });
const found = (...statuses: Status[]): Book =>
  ({ ...book("가"), statuses: Object.fromEntries(statuses.map((status, n) => [String(n), status])) });

test("기다리는 책이 모두 들어가는 질문을 적게 고른다", () => {
  const questions = [question("a", "가"), question("b", "가", "나"), question("c", "다", "라")];
  assert.deepEqual(questionsOf([book("가"), book("나"), book("다")], questions), ["b", "c"]);
});

test("이번 주 추천에 없는 책이나 저자가 다른 책 때문에 질문을 고르지 않는다", () => {
  assert.deepEqual(questionsOf([book("없는 책"), book("가", "다른 저자")], [question("a", "가")]), []);
});

test("한 도서관에라도 돌아왔으면 빌릴 수 있다", () => {
  assert.equal(stateOf(found("대출 중", "대출 가능")), "대출 가능");
});

test("빌릴 수 없으면 대출 중, 확인 못 함 순으로 알린다", () => {
  assert.equal(stateOf(found("소장 안 함", "확인 못 함", "대출 중")), "대출 중");
  assert.equal(stateOf(found("소장 안 함", "확인 못 함")), "확인 못 함");
  assert.equal(stateOf(found("소장 안 함")), "소장 안 함");
});
