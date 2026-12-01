"""Create the SQL views (the business questions) in the SQLite database."""

import sqlite3
from pathlib import Path

VIEWS_SQL = Path(__file__).parent / "sql" / "views.sql"


def build_views(db_path: str) -> None:
    with sqlite3.connect(db_path) as con:
        con.executescript(VIEWS_SQL.read_text(encoding="utf-8"))


def ensure_db(db_path: str) -> str:
    """Build the database from the raw CSV if it is missing, and (re)create the views.

    Views are cheap to rebuild, so this always runs build_views: a DB made by an
    older version or by `python clean.py` alone still gets them.
    """
    if not Path(db_path).exists():
        import pandas as pd

        from clean import clean, write_db
        from generate_data import RAW_PATH

        raw = pd.read_csv(RAW_PATH, dtype=str, keep_default_na=False)
        tables, report = clean(raw)
        write_db(tables, report, db_path)
    build_views(db_path)
    return db_path
