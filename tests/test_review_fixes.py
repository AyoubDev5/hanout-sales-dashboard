"""Tests added after the final review."""

import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from clean import clean, write_db  # noqa: E402
from db import ensure_db  # noqa: E402
from generate_data import generate  # noqa: E402
from pipeline import results_markdown, run  # noqa: E402
from queries import ventes_par_ville  # noqa: E402


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    path = str(tmp_path_factory.mktemp("r") / "h.db")
    run(path)
    return path


def test_unknown_is_not_counted_as_a_client(db):
    with sqlite3.connect(db) as con:
        named = con.execute("SELECT COUNT(*) FROM clients WHERE nom <> 'unknown'").fetchone()[0]
        per_city = con.execute("SELECT SUM(clients) FROM v_villes").fetchone()[0]
    assert per_city == named
    assert ventes_par_ville(db)["clients"].sum() == named
    assert f"(out of {named} named clients)" in results_markdown(db)


def test_results_show_gross_and_net(db):
    md = results_markdown(db)
    assert "Gross sales" in md and "Net sales after returns" in md


def test_ensure_db_adds_missing_views(tmp_path):
    path = str(tmp_path / "noviews.db")
    tables, report = clean(generate(42))
    write_db(tables, report, path)  # tables only, like `python clean.py` used to do
    ensure_db(path)
    with sqlite3.connect(path) as con:
        assert con.execute("SELECT COUNT(*) FROM v_ventes").fetchone()[0] > 0


def test_app_runs_with_honest_labels(db, monkeypatch):
    from streamlit.testing.v1 import AppTest

    import clean as clean_mod
    monkeypatch.setattr(clean_mod, "DB_PATH", Path(db))
    expected = {
        "views/overview.py": ["Gross sales", "Sales lines", "Average sale", "Credit sales (carnet)"],
        "views/products.py": ["Top product", "Top 3 share", "Products sold"],
        "views/clients.py": ["Named clients", "Top 10 share", "Credit sales (carnet)"],
        "views/cleaning.py": ["Rows removed", "Rows moved to returns", "Values fixed"],
    }
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    for page, labels in expected.items():
        at.switch_page(page).run()
        assert not at.exception, (page, at.exception)
        html = "\n".join(m.value for m in at.markdown)
        for label in labels:
            assert f'<p class="kpi-label">{label}' in html, (page, label)
        assert "Synthetic data" in html  # disclosure in the sidebar on every page


def test_no_deprecated_width_argument():
    assert "use_container_width" not in (ROOT / "app.py").read_text(encoding="utf-8")
