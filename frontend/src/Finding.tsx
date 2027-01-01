import type { Comparison } from "./api";
import { dayBefore, findingOf } from "./comparison";

const SLOTS = 25; // 책 한 자리가 4%다

export function Finding({ comparison, week }: { comparison: Comparison; week: string }) {
  const { rows, top } = findingOf(comparison);
  if (rows.length < 2) return null;
  const most = rows[0], least = rows[rows.length - 1];
  return (
    <section className="finding" aria-labelledby="finding">
      <p className="tag">이번 주 발견</p>
      <details>
        <summary><h2 id="finding">{most.percent - least.percent >= 5
          ? <>같은 AI 추천 책인데 {most.name}에서는 <b>{most.percent}%</b>가 대출 중, {least.name}에서는 <b>{least.percent}%</b>예요</>
          : <>AI 추천 책은 큰 도서관 {rows.length}곳에서 비슷하게 {least.percent}~{most.percent}%가 대출 중이에요</>}</h2></summary>
        <ul className="shelves">
          {rows.map((row) => (
            <li key={row.name}>
              <p>{row.name} <span>소장한 {row.held}권 중 {row.onLoan.length}권 대출 중</span></p>
              <div className="shelf" aria-hidden>
                {Array.from({ length: SLOTS }, (_, n) =>
                  <i key={n} className={n < Math.round(row.percent / 100 * SLOTS) ? "gone" : undefined} />)}
              </div>
            </li>
          ))}
        </ul>
        <p className="note">책장의 빈자리가 대출 중인 책이에요.</p>
        {top.checks > 0 && (
          <p>가장 많은 AI({top.ais}곳)가 추천한 {top.books}권은 이 도서관들에서 확인한 {top.checks}번
            중 <b>{top.available}번</b> 빌릴 수 있었어요.</p>
        )}
        <h3>어떻게 셌나요?</h3>
        <p>GenRank.com {week} 측정 주에 <a href="#all-questions">AI에게 한 질문</a>에서 2곳 이상이 추천한 책 {comparison.books.length}권을 큰 도서관 {rows.length}곳에서
          조회했어요. 대출 상태는 도서관 정보나루의 {dayBefore(comparison.checked_on)} 기준이고, 책마다 많이 빌리는 판본 3개까지만
          봤어요. 하루치 결과라 다른 날이나 다른 도서관에서는 다를 수 있어요.</p>
        {rows.map((row) => row.onLoan.length > 0 && (
          <p key={row.name}><b>{row.name}에서 대출 중:</b> {row.onLoan.join(", ")}</p>
        ))}
      </details>
    </section>
  );
}
