"""Create the SQL views (the business questions) in the SQLite database."""

import sqlite3
from pathlib import Path

VIEWS_SQL = Path(__file__).parent / "sql" / "views.sql"


def build_views(db_path: str) -> None:
    with sqlite3.connect(db_path) as con:
        con.executescript(VIEWS_SQL.read_text(encoding="utf-8"))
