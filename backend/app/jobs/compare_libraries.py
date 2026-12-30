"""큰 도서관들을 견준 뒤 화면을 다시 만들게 한다. 정보나루를 최대 1,500번쯤 부른다.

실행: python -m backend.app.jobs.compare_libraries
"""
from datetime import datetime, timedelta, timezone
from functools import partial

from backend.app import db
from backend.app.clients.data4library import check_loan
from backend.app.clients.render import rebuild_site
from backend.app.config import read_env
from backend.app.loans.comparison import LIBRARIES, compare

KST = timezone(timedelta(hours=9))


def main():
    keys = read_env()
    try:
        with db.connect() as conn:
            db.create_tables(conn)
            saved = compare(conn, LIBRARIES, datetime.now(KST).date(),
                            partial(check_loan, key=keys["DATA4LIBRARY_API_KEY"]))
        print("도서관 견주기:", "저장함" if saved else "확인하지 못한 책이 많아 지난 결과를 둠")
    finally:  # 견주지 못해도 새 추천 도서는 화면에 나와야 한다
        if hook := keys.get("RENDER_DEPLOY_HOOK"):  # 서버의 .env에만 있다
            print("화면 다시 만들기:", "요청함" if rebuild_site(hook) else "요청 실패, 내일 다시 함")


if __name__ == "__main__":
    main()
