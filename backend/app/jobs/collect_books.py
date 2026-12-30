"""이번 주 추천 도서를 만든다: GenRank 수집 → ISBN 연결 → 검수표 적용.

실행: python -m backend.app.jobs.collect_books
확정하지 못한 새 이름은 data/review.csv에 "확인 필요"로 추가한다.
"""
import csv
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from backend.app import db
from backend.app.books.names import recommended_names
from backend.app.books.review import COLUMNS, recommended_books, resolve, rows_to_check
from backend.app.books.store import save_books
from backend.app.clients.data4library import search_books
from backend.app.clients.genrank import question_results
from backend.app.clients.render import rebuild_site
from backend.app.config import ROOT, read_env
from backend.app.questions import SLUGS

REVIEW = ROOT / "data" / "review.csv"
CACHE = ROOT / "data" / "cache"  # 다시 실행할 때 호출 한도를 쓰지 않게 한다. Git에 올리지 않는다.
KST = timezone(timedelta(hours=9))


def main():
    keys = read_env()
    CACHE.mkdir(parents=True, exist_ok=True)
    week, results = this_week_results(keys["GENRANK_API_KEY"])
    names = recommended_names(results)
    answers = [answer["response_text"] or "" for result in results for answer in result["responses"]]
    review = read_review()

    searches_file = CACHE / "searches.json"
    searches = read_json(searches_file, {})

    def search(title):
        if title not in searches:
            searches[title] = search_books(title, keys["DATA4LIBRARY_API_KEY"])
        return searches[title]

    try:
        with ThreadPoolExecutor(4) as pool:
            matches = list(pool.map(lambda name: resolve([name.name], answers, search, review)[0],
                                    names))
    finally:
        write_json(searches_file, dict(searches))

    books = recommended_books(names, matches)
    questions = [{"slug": result["question"]["slug"], "text": result["question"]["text"],
                  "category": result["question"]["categories"][0]} for result in results]
    with db.connect() as conn:
        db.create_tables(conn)
        save_books(conn, week, questions, books)
    new_rows = rows_to_check(matches, review)
    write_review(review + new_rows)
    print(week, dict(Counter(found.status for found in matches)), f"추천 도서 {len(books)}권,",
          f"검수표에 추가 {len(new_rows)}개")
    if hook := keys.get("RENDER_DEPLOY_HOOK"):  # 서버의 .env에만 있다
        print("화면 다시 만들기:", "요청함" if rebuild_site(hook) else "요청 실패, 내일 다시 함")


def this_week_results(key):
    """주는 일요일 0시(한국 시간)에 시작한다. 이번 주 답을 이미 받았으면 다시 부르지 않는다."""
    today = datetime.now(KST).date()
    week = str(today - timedelta(days=(today.weekday() + 1) % 7))
    saved = CACHE / f"genrank-{week}.json"
    if not saved.exists():
        body = question_results(SLUGS, key)
        weeks = {result["week_start"] for result in body["results"]}
        if weeks - {week, None} or week not in weeks:
            raise SystemExit(f"이번 주({week}) 답이 아직 없음: {weeks}")
        if body["missing"]:
            print("답을 받지 못한 질문:", body["missing"])
        write_json(saved, body["results"])
    results = read_json(saved, None)
    failed = [(result["question"]["slug"], answer["model_id"]) for result in results
              for answer in result["responses"] if answer["status"] == "failed"]
    if failed:
        print("응답에 실패한 AI가 있어 추천 수가 적을 수 있음:", failed)
    return week, results


def read_json(path, default):
    return json.loads(path.read_text("utf-8")) if path.exists() else default


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False), "utf-8")


def read_review():
    if not REVIEW.exists():
        return []
    with REVIEW.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def write_review(rows):
    """엑셀에서 한글이 깨지지 않게 BOM을 붙인다."""
    with REVIEW.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
