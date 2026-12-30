/** 추천 도서와 대출 상태 → 결과 위에 보여 줄 문장. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { facts } from "./facts.ts";
import type { Book, Status } from "./api.ts";

const book = (title: string, ais: number, ...statuses: Status[]): Book => ({
  title, author: "저자", class_no: "813.7", ais,
  statuses: Object.fromEntries(statuses.map((status, n) => [String(n), status])),
});

test("추천 도서 중 내 도서관에 있는 책을 센다. 대출 중인 책도 있는 책이다", () => {
  assert.deepEqual(facts([
    book("화차", 2, "대출 가능", "소장 안 함"), book("악의", 2, "소장 안 함", "대출 중"),
    book("고백", 2, "소장 안 함", "소장 안 함"),
  ]), ["AI들이 추천한 3권 중 2권이 내 도서관에 있어요."]);
});

test("확인하지 못한 책은 없다고 하지 않고 셈에서 뺀다", () => {
  assert.deepEqual(facts([
    book("화차", 2, "대출 가능", "확인 못 함"), book("악의", 2, "소장 안 함", "확인 못 함"),
    book("고백", 2, "소장 안 함", "소장 안 함"),
  ]), ["AI들이 추천한 책 중 확인한 2권에서 1권이 내 도서관에 있어요."]);
});

test("모두 확인하지 못했거나 책이 없으면 아무 말도 하지 않는다", () => {
  assert.deepEqual(facts([book("화차", 5, "확인 못 함"), book("악의", 2, "확인 못 함")]), []);
  assert.deepEqual(facts([]), []);
});

test("내 도서관에 한 권도 없으면 0권 대신 없다고 말한다", () => {
  assert.deepEqual(facts([book("화차", 2, "소장 안 함"), book("악의", 2, "소장 안 함")]),
    ["AI들이 추천한 2권 중 내 도서관에 있는 책은 없어요."]);
});

test("가장 많은 AI가 추천한 책을 빌릴 수 있는지 알려 준다", () => {
  const second = (...statuses: Status[]) =>
    facts([book("화차", 5, ...statuses), book("악의", 2, "소장 안 함", "소장 안 함")])[1];

  assert.equal(second("대출 가능", "대출 중"),
    "가장 많은 AI(5곳)가 추천한 『화차』, 어제 기준으로 빌릴 수 있어요.");
  assert.equal(second("대출 중", "소장 안 함"),
    "가장 많은 AI(5곳)가 추천한 『화차』, 어제 기준으로 대출 중이에요.");
  assert.equal(second("소장 안 함", "소장 안 함"),
    "가장 많은 AI(5곳)가 추천한 『화차』, 내 도서관에는 없어요.");
});

test("한 도서관이라도 확인하지 못해 빌릴 수 있는지 모르면 그 문장을 뺀다", () => {
  assert.equal(facts([book("화차", 5, "대출 중", "확인 못 함"), book("악의", 2, "소장 안 함")]).length, 1);
});

test("가장 많이 추천된 책이 여러 권이면 그중 몇 권을 빌릴 수 있는지 말한다", () => {
  assert.equal(facts([book("화차", 5, "대출 가능"), book("악의", 5, "대출 중"),
    book("고백", 5, "소장 안 함"), book("빙과", 2, "대출 가능")])[1],
    "가장 많은 AI(5곳)가 추천한 3권 중 1권은 어제 기준으로 빌릴 수 있어요.");
  assert.equal(facts([book("화차", 5, "대출 중"), book("악의", 5, "소장 안 함"),
    book("빙과", 2, "대출 가능")])[1],
    "가장 많은 AI(5곳)가 추천한 2권은 어제 기준으로 모두 빌릴 수 없어요.");
});
