// 상황과 질문마다 내용이 들어 있는 HTML을 만든다. vite build 두 번(화면, src/server.tsx) 뒤에 실행한다.
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { pages, render, SITE } from "../dist-server/server.js";

const template = readFileSync("dist/index.html", "utf8");
const escape = (text) => text.replace(/[&<>"]/g, (one) => `&#${one.charCodeAt(0)};`);

function fill(html, mark, value) {
  if (html.split(mark).length !== 2) throw new Error(`index.html에 ${mark}가 하나 있어야 함`);
  return html.replace(mark, () => value);
}

for (const page of pages) {
  // 새 질문의 공유 그림을 아직 안 그렸으면 상황 그림을 쓴다.
  const image = existsSync(`dist/og/${page.image}.png`) ? page.image : page.situation.slug;
  const head = [
    `<title>${escape(page.title)}</title>`,
    `<meta name="description" content="${escape(page.description)}" />`,
    `<link rel="canonical" href="${SITE}${page.path}" />`,
    `<meta property="og:type" content="website" />`,
    `<meta property="og:locale" content="ko_KR" />`,
    `<meta property="og:title" content="${escape(page.title)}" />`,
    `<meta property="og:description" content="${escape(page.description)}" />`,
    `<meta property="og:url" content="${SITE}${page.path}" />`,
    `<meta property="og:image" content="${SITE}/og/${image}.png" />`,
    `<meta property="og:image:width" content="1200" />`,
    `<meta property="og:image:height" content="630" />`,
    `<meta name="twitter:card" content="summary_large_image" />`,
  ].join("\n    ");
  const html = fill(fill(template, "<title>AI가 추천한 책, 우리 동네 도서관에서</title>", head),
    '<div id="root"></div>', `<div id="root">${render(page.path)}</div>`);
  mkdirSync(`dist${page.path}`, { recursive: true });
  writeFileSync(`dist${page.path}index.html`, html);
}

writeFileSync("dist/sitemap.xml", `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${pages.map((page) => `  <url><loc>${SITE}${page.path}</loc></url>`).join("\n")}
</urlset>
`);
writeFileSync("dist/robots.txt", `User-agent: *\nAllow: /\n\nSitemap: ${SITE}/sitemap.xml\n`);
rmSync("dist-server", { recursive: true });
console.log(`페이지 ${pages.length}개`);
