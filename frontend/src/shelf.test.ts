import assert from "node:assert/strict";
import { test } from "node:test";
import { shelfOf, type ShelfBook } from "./shelf.ts";

const book = (title: string, ais: number, status: ShelfBook["status"]): ShelfBook => ({ title, author: "저자", ais, status });

test("소장한 책 가운데 대출 중인 비율을 센다", () => {
  const shelf = shelfOf([book("가", 6, "대출 중"), book("나", 5, "대출 가능"), book("다", 4, "대출 가능"), book("라", 2, "소장 안 함")]);
  assert.deepEqual([shelf.held.length, shelf.gone.length, shelf.notHeld.length, shelf.percent], [3, 1, 1, 33]);
});

test("서가에 남은 책 중 가장 많은 AI가 추천한 책을 알려 준다", () => {
  const shelf = shelfOf([book("가", 6, "대출 중"), book("나", 5, "대출 가능"), book("다", 5, "대출 가능"), book("라", 2, "대출 가능")]);
  assert.deepEqual([shelf.waiting.map((one) => one.title), shelf.waiting[0].ais], [["나", "다"], 5]);
});

test("확인하지 못한 책은 세지 않고, 많으면 비율을 말하지 않는다", () => {
  const known = Array.from({ length: 19 }, (_, n) => book(`책${n}`, 2, "대출 가능"));
  assert.equal(shelfOf([...known, book("가", 2, "확인 못 함")]).percent, 0);
  assert.equal(shelfOf([...known, book("가", 2, "확인 못 함"), book("나", 2, "확인 못 함")]).percent, undefined);
});

test("소장한 책이 없으면 비율이 없다", () => {
  assert.equal(shelfOf([book("가", 2, "소장 안 함")]).percent, undefined);
});

test("소장한 책의 90% 이상이 대출 중이면 휴관일 수 있어 비율을 말하지 않는다", () => {
  const shelf = (gone: number) => shelfOf(Array.from({ length: 20 }, (_, n) => book(`책${n}`, 2, n < gone ? "대출 중" : "대출 가능")));
  assert.deepEqual([shelf(17).maybeClosed, shelf(17).percent], [false, 85]);
  assert.deepEqual([shelf(18).maybeClosed, shelf(18).percent], [true, undefined]);
});
