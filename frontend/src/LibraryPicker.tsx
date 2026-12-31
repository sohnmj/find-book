import { useEffect, useState } from "react";
import { getLibraries, getRegions, type Library } from "./api";

export function LibraryPicker({ chosen, max = 3, onDone }: {
  chosen: Library[];
  max?: number;
  onDone: (libraries: Library[]) => void;
}) {
  const [regions, setRegions] = useState<Record<string, string[]>>({});
  const [sido, setSido] = useState("");
  const [sigungu, setSigungu] = useState("");
  const [libraries, setLibraries] = useState<Library[]>([]);
  const [picked, setPicked] = useState(chosen);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    getRegions().then(setRegions).catch(() => setFailed(true));
  }, []);

  useEffect(() => {
    if (!sigungu) return;
    let current = true;
    getLibraries(sido, sigungu)
      .then((found) => current && setLibraries(found))
      .catch(() => current && setFailed(true));
    return () => { current = false; };
  }, [sido, sigungu]);

  function chooseSido(next: string) {
    const only = regions[next]?.length === 1 ? regions[next][0] : "";
    setSido(next);
    setSigungu(only);
    setLibraries([]);
  }

  const isPicked = (library: Library) => picked.some((one) => one.code === library.code);
  function toggle({ code, name, homepage, address }: Library) {
    setPicked(picked.some((one) => one.code === code)
      ? picked.filter((one) => one.code !== code)
      : [...picked, { code, name, homepage, address }]);
  }

  return (
    <div className="picker">
      {failed && <p className="notice" role="alert">도서관 목록을 불러오지 못했어요. 새로고침해 주세요.</p>}
      <div className="selects">
        <label>시·도
          <select value={sido} onChange={(event) => chooseSido(event.target.value)}>
            <option value="" disabled>선택</option>
            {Object.keys(regions).map((name) => <option key={name}>{name}</option>)}
          </select>
        </label>
        <label>시·군·구
          <select value={sigungu} disabled={!sido}
            onChange={(event) => { setLibraries([]); setSigungu(event.target.value); }}>
            <option value="" disabled>선택</option>
            {(regions[sido] ?? []).map((name) => <option key={name}>{name}</option>)}
          </select>
        </label>
      </div>
      {libraries.length > 0 && (
        <ul className="library-list">
          {libraries.map((library) => (
            <li key={library.code}>
              <label>
                <input type="checkbox" checked={isPicked(library)} onChange={() => toggle(library)}
                  disabled={!isPicked(library) && picked.length >= max} />
                {library.name}
              </label>
            </li>
          ))}
        </ul>
      )}
      {picked.length > 0 && (
        <ul className="picked" aria-label="고른 도서관">
          {picked.map((library) => (
            <li key={library.code}>
              <button type="button" onClick={() => toggle(library)}
                aria-label={`${library.name} 빼기`}>{library.name} <span aria-hidden>×</span></button>
            </li>
          ))}
        </ul>
      )}
      <button type="button" className="primary" disabled={!picked.length}
        onClick={() => onDone(picked)}>
        {picked.length ? `${picked.length}곳으로 정하기` : max > 1 ? `도서관을 ${max}곳까지 고르세요` : "도서관을 고르세요"}
      </button>
    </div>
  );
}
