import { useEffect, useRef, useState, type ComponentProps, type MouseEvent, type ReactNode } from "react";
import type { Situation } from "./api";
import { situationPath } from "./pages";

/** 홈의 책장. 책 한 권이 상황 하나이고, 누르면 꽂힌 채로 솟으며 아래에 질문이 펼쳐진다. */
export function Bookshelf({ situations, week, questionItem, booksLink }: {
  situations: Situation[];
  week: string;
  questionItem: (question: Situation["questions"][number]) => ReactNode;
  booksLink: (situation: Situation) => ComponentProps<"a">;
}) {
  const [opened, setOpened] = useState<Situation>();
  // 닫히는 동안에도 내용이 남아 있어야 부드럽게 접힌다.
  const [shown, setShown] = useState<Situation>();
  const panel = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!opened) return;
    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const timer = setTimeout(() => panel.current?.scrollIntoView({ block: "nearest", behavior: still ? "auto" : "smooth" }), still ? 0 : 320);
    return () => clearTimeout(timer);
  }, [opened]);

  /** 링크는 그대로 두어 새 탭으로 열거나 검색엔진이 따라갈 수 있다. */
  const open = (event: MouseEvent, situation: Situation) => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    setOpened(situation === opened ? undefined : situation);
    setShown(situation);
  };

  return (
    <>
      <ul className="tomes tw:grid tw:grid-cols-5 tw:items-end tw:gap-x-[3px] tw:min-[720px]:grid-cols-9 tw:min-[720px]:gap-x-1">
        {situations.map((situation) => {
          const isOpen = situation === opened;
          return (
            <li key={situation.slug} className="tw:flex tw:items-end">
              <a href={situationPath(situation)} aria-expanded={isOpen} aria-controls="questions-of"
                onClick={(event) => open(event, situation)}
                className={`tome tw:group tw:relative tw:flex tw:w-full tw:origin-bottom tw:flex-col tw:items-center tw:no-underline tw:transition-transform tw:duration-300 tw:ease-out tw:hover:z-10 tw:hover:-translate-y-2 tw:hover:scale-105 tw:active:scale-100 tw:motion-reduce:transition-none ${isOpen ? "tw:z-10 tw:-translate-y-3 tw:scale-105" : ""}`}>
                <span className="title tw:flex tw:flex-1 tw:items-center tw:justify-center tw:whitespace-nowrap tw:font-bold">{situation.name}</span>
                <span className={`badge tw:flex tw:items-center tw:justify-center tw:gap-1 tw:rounded-full tw:whitespace-nowrap tw:transition tw:duration-300 tw:group-hover:scale-110 tw:motion-reduce:transition-none ${isOpen ? "lit tw:scale-110" : ""}`}>
                  <svg viewBox="0 0 16 16" aria-hidden className="tw:hidden tw:size-3 tw:min-[800px]:block" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round">
                    <circle cx="8" cy="8" r="6.5" /><path d="M6.2 6.3a1.9 1.9 0 1 1 2.6 1.8c-.5.2-.8.5-.8 1.1M8 11.5v.1" />
                  </svg>
                  질문 {situation.questions.length}개
                </span>
              </a>
            </li>
          );
        })}
      </ul>
      <div ref={panel} id="questions-of" inert={!opened}
        className={`tw:grid tw:scroll-my-4 tw:transition-[grid-template-rows] tw:duration-300 tw:ease-out tw:motion-reduce:transition-none ${opened ? "tw:grid-rows-[1fr]" : "tw:grid-rows-[0fr]"}`}>
        <div className="tw:min-h-0 tw:overflow-hidden">
          {shown && (
            <section className="opened" aria-labelledby="opened">
              <h3 id="opened">{shown.name}</h3>
              <p>AI에게 실제로 한 질문이에요. ({week} 측정 주)</p>
              <ul className="questions">{shown.questions.map(questionItem)}</ul>
              <a className="primary" {...booksLink(shown)}>추천 책 {shown.books.length}권 보기</a>
            </section>
          )}
        </div>
      </div>
    </>
  );
}
