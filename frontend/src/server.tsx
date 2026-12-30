/** 빌드할 때 scripts/prerender.mjs가 부른다. */
import { renderToString } from "react-dom/server";
import { App } from "./App";

export { pages, SITE } from "./pages";
export const render = (path: string) => renderToString(<App initialPath={path} />);
