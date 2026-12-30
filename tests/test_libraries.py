"""지역에서 도서관을 고른다. 도서관 정보는 2026-12-30에 정보나루에서 받은 것을 줄인 것이다."""
from backend.app.libraries.store import libraries_in, regions, save_libraries

DAEGU = {"libCode": "127058", "libName": "2.28도서관", "address": "대구광역시 중구 2&middot;28길 9",
         "homepage": "http://library.daegu.go.kr/228lib/index.do"}
SAMGAKSAN = {"libCode": "111465", "libName": "삼각산어린이도서관",
             "address": "서울특별시 강북구 삼양로19길 34", "homepage": "https://www.gblib.or.kr/kids/"}
SEJONG = {"libCode": "1", "libName": "국립세종도서관", "address": "세종특별자치시 다솜3로 48",
          "homepage": "-"}
NO_ADDRESS = {"libCode": "141073", "libName": "고양시립백석도서관", "homepage": "-"}


def test_시군구의_도서관만_나온다(conn):
    save_libraries(conn, [DAEGU, SAMGAKSAN])

    assert libraries_in(conn, "대구광역시", "중구") == [
        {"code": "127058", "name": "2.28도서관", "address": "대구광역시 중구 2·28길 9",
         "homepage": "http://library.daegu.go.kr/228lib/index.do"}]


def test_시도마다_시군구를_고를_수_있다(conn):
    save_libraries(conn, [DAEGU, SAMGAKSAN])

    assert regions(conn) == {"대구광역시": ["중구"], "서울특별시": ["강북구"]}


def test_시군구가_없는_세종시와_주소가_없는_도서관도_고를_수_있다(conn):
    save_libraries(conn, [SEJONG, NO_ADDRESS])

    assert regions(conn) == {"기타": ["전체"], "세종특별자치시": ["전체"]}
    assert libraries_in(conn, "세종특별자치시", "전체")[0]["homepage"] == ""


def test_다시_수집하면_바뀐_정보로_고치고_사라진_도서관을_지운다(conn):
    save_libraries(conn, [DAEGU, SAMGAKSAN])
    save_libraries(conn, [DAEGU | {"libName": "새 이름"}])

    assert regions(conn) == {"대구광역시": ["중구"]}
    assert libraries_in(conn, "대구광역시", "중구")[0]["name"] == "새 이름"
