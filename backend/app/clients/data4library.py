"""도서관 정보나루 API."""
import time

import httpx

URL = "https://data4library.kr/api/"


class LibraryError(Exception):
    """요청 주소에 키가 들어 있으므로 주소가 담긴 원래 예외를 그대로 내보내지 않는다."""


def search_books(title, key):
    body = call("srchBooks", key, "docs", title=title, pageSize=100)
    return [item["doc"] for item in body["docs"]]


def all_libraries(key):
    body = call("libSrch", key, "libs", pageSize=5000)
    if len(body["libs"]) < body["numFound"]:
        raise LibraryError(f"도서관 {body['numFound']}곳 중 {len(body['libs'])}곳만 받음")
    return [item["lib"] for item in body["libs"]]


def check_loan(library_code, isbn, key):
    """(소장, 대출 가능). 화면이 기다리므로 오래 다시 시도하지 않는다."""
    result = call("bookExist", key, "result", attempts=2, timeout=5,
                  libCode=library_code, isbn13=isbn)["result"]
    return result["hasBook"] == "Y", result["loanAvailable"] == "Y"


def call(operation, key, expected, attempts=3, timeout=25, **params):
    for attempt in range(1, attempts + 1):
        try:
            response = httpx.get(URL + operation, timeout=timeout,
                                 params={"authKey": key, "format": "json", **params})
            body = response.json()["response"]
            if expected in body:
                return body
            problem = str(body.get("error") or body)[:200]
        except (httpx.HTTPError, ValueError, KeyError) as error:
            problem = type(error).__name__
        if attempt < attempts:
            time.sleep(attempt)
    raise LibraryError(f"{operation} 실패: {problem.replace(key, '***')}")
