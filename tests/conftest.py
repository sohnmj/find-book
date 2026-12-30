import psycopg
import pytest

from backend.app import db


@pytest.fixture
def conn():
    """실제 PostgreSQL의 임시 스키마. 끝나면 되돌리므로 개발용 데이터를 건드리지 않는다."""
    try:
        connection = db.connect()
    except psycopg.OperationalError as error:
        pytest.fail(f"DB에 연결하지 못했습니다. 먼저 `docker compose up -d db`를 실행하세요.\n{error}")
    connection.execute("CREATE SCHEMA test_only")
    connection.execute("SET LOCAL search_path TO test_only")
    db.create_tables(connection)
    yield connection
    connection.rollback()
    connection.close()
