import type { ShelfBook } from "./shelf";

const WIDTH = 1080, HEIGHT = 1350, SIDE = 72;
const CLOTH = ["#1b5549", "#c9a24e", "#8a3b21", "#1f4468", "#ddd4bf", "#5b3350"];
const FONT = '"Pretendard Variable", Pretendard, sans-serif';

/** 공유할 책장 그림. 화면을 찍지 않고 따로 그려서 어느 휴대폰에서나 같은 크기로 나온다. */
export async function drawShelf({ library, percent, held, gone, day }: {
  library: string; percent: number; held: ShelfBook[]; gone: ShelfBook[]; day: string;
}): Promise<Blob> {
  const canvas = Object.assign(document.createElement("canvas"), { width: WIDTH, height: HEIGHT });
  const pen = canvas.getContext("2d")!;
  const lines = [library, "AI 추천 책 가운데", `${percent}%가 대출 중`];
  const foot = [`${day} 기준 · 소장한 ${held.length}권 중 ${gone.length}권이 빈자리`, "우리 동네 책장도 만들어 보세요", "find-book-c5rd.onrender.com/shelf", "출처: GenRank.com, 도서관 정보나루"];
  await Promise.all([500, 800].map((weight) => document.fonts.load(`${weight} 40px ${FONT}`, [...lines, ...foot].join(""))));
  const write = (text: string, y: number, size: number, weight: number, color: string) => {
    do pen.font = `${weight} ${size}px ${FONT}`; while (pen.measureText(text).width > WIDTH - SIDE * 2 && --size > 20);
    pen.fillStyle = color;
    pen.fillText(text, SIDE, y);
  };
  pen.fillStyle = "#17352b";
  pen.fillRect(0, 0, WIDTH, HEIGHT);
  write(lines[0], 136, 60, 800, "#ffffff");
  write(lines[1], 214, 44, 500, "#cfe0d8");
  write(lines[2], 330, 104, 800, "#ffd34d");

  const top = 400, bottom = 1090, board = 14, columns = 24;
  const rows = Math.ceil(held.length / columns);
  const row = (bottom - top) / rows, slot = (WIDTH - SIDE * 2 - 32) / columns;
  const most = Math.max(...held.map((book) => book.ais));
  pen.fillStyle = "#b5854f";
  pen.fillRect(SIDE, top - 16, WIDTH - SIDE * 2, bottom - top + 16);
  for (let n = 0; n < rows; n++) {
    pen.fillStyle = "#0d211a";
    pen.fillRect(SIDE + 16, top + n * row, WIDTH - SIDE * 2 - 32, row - board);
  }
  held.forEach((book, n) => {
    const height = Math.min(row - board - 8, 150) * (0.55 + 0.45 * book.ais / most);
    const x = SIDE + 16 + (n % columns) * slot + 2, y = top + (Math.floor(n / columns) + 1) * row - board - height;
    if (gone.includes(book)) {
      pen.strokeStyle = "rgb(255 255 255 / .3)";
      pen.setLineDash([6, 6]);
      pen.strokeRect(x + 1, y + 1, slot - 6, height - 2);
    } else {
      pen.fillStyle = CLOTH[n % CLOTH.length];
      pen.fillRect(x, y, slot - 4, height);
    }
  });
  write(foot[0], 1146, 32, 500, "#cfe0d8");
  write(foot[1], 1220, 40, 800, "#ffffff");
  write(foot[2], 1270, 32, 500, "#ffffff");
  write(foot[3], 1318, 26, 500, "#cfe0d8");
  return new Promise((done, fail) => canvas.toBlob((blob) => blob ? done(blob) : fail(new Error("그림을 만들지 못함")), "image/png"));
}
