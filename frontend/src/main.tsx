import "pretendard/dist/web/variable/pretendardvariable-dynamic-subset.css";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import "./style.css";

// 미리 만든 HTML에는 저장된 도서관과 읽은 책이 없어 이어 쓰지 않고 새로 그린다.
createRoot(document.getElementById("root")!).render(<App initialPath={location.pathname} />);
