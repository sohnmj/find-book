// 이번 주 추천 도서를 받아 src/data.json에 저장한다. 화면과 미리 만드는 페이지가 이 파일을 쓴다.
// 받지 못하면 빌드를 멈춘다. 배포가 실패하면 Render는 이전 화면을 그대로 둔다.
import { writeFileSync } from "node:fs";

const api = process.env.API_URL ?? "https://find-book-c5rd.onrender.com";
const response = await fetch(`${api}/api/situations`, { signal: AbortSignal.timeout(60_000) });
if (!response.ok) throw new Error(`추천 도서를 받지 못함: ${response.status}`);
const data = await response.json();
if (!("comparison" in data) || !data.week || !data.situations.length || !data.situations.every((one) => one.slug && one.books?.length)) {
  throw new Error("추천 도서가 비었거나 서버가 예전 버전임");
}
writeFileSync(new URL("../src/data.json", import.meta.url), JSON.stringify(data));
console.log(`${data.week} 측정 주, 상황 ${data.situations.length}개`);
