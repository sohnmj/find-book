"""PostgreSQL 연결."""
import os
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

LOCAL = "postgresql://books:local-only@127.0.0.1:54329/books"  # compose.yaml의 개발용 DB
SCHEMA = Path(__file__).with_name("schema.sql")


def connect():
    return psycopg.connect(os.environ.get("DATABASE_URL", LOCAL), row_factory=dict_row,
                           connect_timeout=5)


def create_tables(conn):
    conn.execute(SCHEMA.read_text("utf-8"))
