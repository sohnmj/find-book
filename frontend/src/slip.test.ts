import assert from "node:assert/strict";
import { test } from "node:test";
import { mapLink, slip, slipText } from "./slip.ts";

const mapo = { code: "1", name: "마포중앙도서관", address: "서울특별시 마포구 성산로 128 (성산동)", homepage: "https://a.kr" };
const seogang = { code: "2", name: "마포서강도서관", address: "서울특별시 마포구 독막로 165", homepage: "" };
const book = (title: string, ...libraries: (typeof mapo)[]) =>
  ({ title, author: "김작가", class_no: "813.6", day: "12월 30일", libraries });

test("담은 책을 빌릴 수 있는 도서관별로 모은다", () => {
  const groups = slip([book("가", mapo), book("나", seogang), book("다", mapo)]);
  assert.deepEqual(groups.map((one) => [one.library.name, one.books.map((b) => b.title)]),
    [["마포중앙도서관", ["가", "다"]], ["마포서강도서관", ["나"]]]);
});

test("여러 도서관에 있는 책은 가장 많이 빌릴 수 있는 한 곳에만 적는다", () => {
  const groups = slip([book("가", mapo, seogang), book("나", seogang), book("다", mapo, seogang), book("라", mapo), book("마", seogang)]);
  assert.deepEqual(groups.map((one) => [one.library.name, one.books.map((b) => b.title)]),
    [["마포서강도서관", ["가", "나", "다", "마"]], ["마포중앙도서관", ["라"]]]);
});

test("담은 책이 없으면 쪽지도 비어 있다", () => {
  assert.deepEqual(slip([]), []);
});

test("보낼 글에 도서관, 주소, 분류번호, 책, 기준일을 적는다", () => {
  assert.equal(slipText(slip([book("가", mapo)])), [
    "이번 주말 빌릴 책", "",
    "마포중앙도서관 (1권)", "서울특별시 마포구 성산로 128 (성산동)",
    "- 813.6 가 / 김작가 (12월 30일 기준)", "",
    "가기 전에 도서관 홈페이지에서 대출 상태를 한 번 더 확인하세요.",
  ].join("\n"));
});

test("길 찾기는 괄호를 뺀 주소로 지도를 연다", () => {
  assert.equal(decodeURIComponent(mapLink(mapo)), "https://map.kakao.com/link/search/서울특별시 마포구 성산로 128");
});

test("예전에 저장해 주소가 없는 도서관은 이름으로 지도를 찾는다", () => {
  assert.equal(decodeURIComponent(mapLink({ code: "1", name: "마포중앙도서관", homepage: "" })),
    "https://map.kakao.com/link/search/마포중앙도서관");
});
