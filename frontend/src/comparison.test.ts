/** 큰 도서관들의 대출 상태 → "이번 주 발견"과 도서관을 고르기 전의 예시. */
import assert from "node:assert/strict";
import { test } from "node:test";
import type { Comparison, Status } from "./api.ts";
import { dayBefore, findingOf, withSample } from "./comparison.ts";

const compared = (...books: [string, number, Status, Status][]): Comparison => ({
  checked_on: "2027-01-01",
  libraries: [{ code: "1", name: "서울 가도서관", homepage: "" }, { code: "2", name: "대전 나도서관", homepage: "" }],
  books: books.map(([title, ais, one, two]) => ({ title, author: "저자", ais, statuses: { 1: one, 2: two } })),
});

test("소장한 책 중 대출 중인 비율을 높은 도서관부터 준다", () => {
  const { rows } = findingOf(compared(
    ["화차", 2, "대출 가능", "대출 중"], ["악의", 2, "대출 가능", "대출 중"],
    ["고백", 2, "대출 중", "대출 중"], ["빙과", 2, "대출 가능", "소장 안 함"],
    ["7년의 밤", 2, "확인 못 함", "대출 가능"]));

  assert.deepEqual(rows, [
    { name: "대전 나도서관", held: 4, percent: 75, onLoan: ["화차", "악의", "고백"] },
    { name: "서울 가도서관", held: 4, percent: 25, onLoan: ["고백"] },
  ]);
});

test("가장 많은 AI가 추천한 책을 몇 번 빌릴 수 있었는지 센다. 확인 못 한 것은 뺀다", () => {
  const { top } = findingOf(compared(["화차", 5, "대출 가능", "대출 중"],
    ["악의", 5, "대출 가능", "확인 못 함"], ["고백", 2, "대출 가능", "대출 가능"]));

  assert.deepEqual(top, { ais: 5, books: 2, checks: 3, available: 2 });
});

test("소장한 책이 없는 도서관은 비율을 만들지 않고 뺀다", () => {
  assert.deepEqual(findingOf(compared(["화차", 2, "대출 중", "소장 안 함"])).rows.map((row) => row.name),
    ["서울 가도서관"]);
});

test("예시는 첫 도서관의 상태를 붙이고 빌릴 수 있는 책을 앞에 둔다", () => {
  const book = (title: string) => ({ title, author: "저자", class_no: "813.7", ais: 2 });
  const found = withSample([book("화차"), book("악의"), book("처음 보는 책")],
    compared(["화차", 2, "대출 중", "대출 가능"], ["악의", 2, "대출 가능", "소장 안 함"]));

  assert.deepEqual(found.map((one) => [one.title, one.statuses]),
    [["악의", { 1: "대출 가능" }], ["화차", { 1: "대출 중" }], ["처음 보는 책", {}]]);
});

test("상태는 조회한 날의 전날 기준이다", () => {
  assert.equal(dayBefore("2027-01-01"), "12월 31일");
  assert.equal(dayBefore("2026-12-30"), "12월 29일");
});
