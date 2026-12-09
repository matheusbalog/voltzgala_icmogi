import os
import sqlite3
from collections.abc import Sequence
from typing import Any

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:
    psycopg = None
    dict_row = None

DB_PATH = "votacao.db"
INTEGRITY_ERRORS = (sqlite3.IntegrityError,) + (
    (psycopg.IntegrityError,) if psycopg else ()
)


class DatabaseConnection:
    def __init__(self, connection: Any, postgres: bool):
        self.connection = connection
        self.postgres = postgres

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        try:
            if exc_type is None:
                self.connection.commit()
            else:
                self.connection.rollback()
        finally:
            self.connection.close()
        return False

    def execute(self, query: str, parameters: Sequence[Any] = ()):
        if self.postgres:
            query = query.replace("?", "%s")
        return self.connection.execute(query, parameters)

    def executemany(self, query: str, parameters: Sequence[Sequence[Any]]):
        if self.postgres:
            query = query.replace("?", "%s")
        return self.connection.executemany(query, parameters)


def get_connection():
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        if psycopg is None:
            raise RuntimeError(
                "DATABASE_URL is set, but psycopg is not installed."
            )
        return DatabaseConnection(
            psycopg.connect(database_url, row_factory=dict_row), postgres=True
        )

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return DatabaseConnection(connection, postgres=False)


def init_db():
    postgres = bool(os.getenv("DATABASE_URL"))
    id_column = "BIGSERIAL PRIMARY KEY" if postgres else "INTEGER PRIMARY KEY AUTOINCREMENT"

    with get_connection() as conn:
        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS votes (
                id {id_column},
                cpf TEXT NOT NULL,
                category TEXT NOT NULL,
                choice TEXT NOT NULL,
                UNIQUE(cpf, category)
            )
        """)
        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS admins (
                id {id_column},
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
        """)
