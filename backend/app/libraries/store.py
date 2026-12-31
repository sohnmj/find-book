"""정보나루 도서관 목록을 저장하고 지역으로 찾는다."""
import html

WHOLE = "전체"  # 세종시처럼 시·군·구가 없는 곳


def save_libraries(conn, libraries):
    with conn.transaction():
        conn.execute("DELETE FROM libraries")
        conn.cursor().executemany(
            "INSERT INTO libraries VALUES (%(code)s, %(name)s, %(sido)s, %(sigungu)s, %(address)s,"
            " %(homepage)s)", [to_row(library) for library in libraries])


def to_row(library):
    address = html.unescape(library.get("address", "")).strip("- ")
    parts = address.split()
    homepage = library.get("homepage", "")
    return {
        "code": library["libCode"],
        "name": html.unescape(library["libName"]),
        "sido": parts[0] if parts else "기타",
        "sigungu": parts[1] if len(parts) > 1 and parts[1][-1] in "시군구" else WHOLE,
        "address": address,
        "homepage": homepage if homepage.startswith("http") else "",
    }


def regions(conn):
    found = {}
    for row in conn.execute("SELECT DISTINCT sido, sigungu FROM libraries ORDER BY sido, sigungu"):
        found.setdefault(row["sido"], []).append(row["sigungu"])
    return found


def libraries_in(conn, sido, sigungu):
    return conn.execute("SELECT code, name, address, homepage FROM libraries"
                        " WHERE sido = %s AND sigungu = %s ORDER BY name", (sido, sigungu)).fetchall()


def exist(conn, codes):
    row = conn.execute("SELECT count(*) AS found FROM libraries WHERE code = ANY(%s)",
                       (codes,)).fetchone()
    return row["found"] == len(set(codes))


def name_of(conn, code):
    row = conn.execute("SELECT name FROM libraries WHERE code = %s", (code,)).fetchone()
    return row and row["name"]
