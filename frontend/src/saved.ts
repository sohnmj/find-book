import { useState } from "react";

/** 브라우저에만 저장한다. 저장이 막힌 브라우저에서는 이번 방문 동안만 기억한다. */
export function useSaved<T>(name: string, initial: T) {
  const [value, setValue] = useState<T>(() => {
    try {
      return JSON.parse(localStorage.getItem(name) ?? "null") ?? initial;
    } catch {
      return initial;
    }
  });
  function save(next: T) {
    setValue(next);
    try {
      localStorage.setItem(name, JSON.stringify(next));
    } catch {
      // 저장하지 못해도 화면은 계속 쓸 수 있다.
    }
  }
  return [value, save] as const;
}
