"""정보나루 도서관 목록을 DB에 저장한다. 실행: python -m backend.app.jobs.collect_libraries"""
from backend.app import db
from backend.app.clients.data4library import all_libraries
from backend.app.config import read_env
from backend.app.libraries.store import regions, save_libraries


def main():
    libraries = all_libraries(read_env()["DATA4LIBRARY_API_KEY"])
    with db.connect() as conn:
        db.create_tables(conn)
        save_libraries(conn, libraries)
        print(f"도서관 {len(libraries)}곳, 시·도 {len(regions(conn))}곳 저장")


if __name__ == "__main__":
    main()
