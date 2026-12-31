export type RecommendedBook = { title: string; author: string; class_no: string; ais: number };
export type Question = { slug: string; text: string; books: RecommendedBook[] };
export type Situation = { slug: string; name: string; books: RecommendedBook[]; questions: Question[] };
export type Library = { code: string; name: string; homepage: string; address?: string };
export type ReadBook = { title: string; author: string; class_no: string };
export type Status = "대출 가능" | "대출 중" | "소장 안 함" | "확인 못 함";
export type Book = ReadBook & { ais: number; statuses: Record<string, Status> };
/** 큰 도서관들에서 하루 한 번 조회한 추천 도서의 대출 상태. 첫 도서관을 예시로 쓴다. */
export type Comparison = {
  checked_on: string;
  libraries: Library[];
  books: { title: string; author: string; ais: number; statuses: Record<string, Status> }[];
};
export type ShelfPart = { library: string; checked_on: string; total: number; books: (RecommendedBook & { status: Status })[] };
export type Found = { books: Book[]; alternatives: Book[] };

async function call<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(path, options);
  if (!response.ok) throw new Error(String(response.status));
  return response.json();
}

export const getRegions = () => call<Record<string, string[]>>("/api/regions");
export const getLibraries = (sido: string, sigungu: string) =>
  call<Library[]>(`/api/libraries?${new URLSearchParams({ sido, sigungu })}`);
export const getShelfPart = (library: string, start: number) =>
  call<ShelfPart>(`/api/shelves/${encodeURIComponent(library)}?start=${start}`);
export const getRecommendations = (questions: string[], libraries: string[], read: ReadBook[]) =>
  call<Found>("/api/recommendations", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ questions, libraries, read }),
  });
