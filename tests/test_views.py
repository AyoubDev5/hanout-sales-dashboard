import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from clean import clean, write_db  # noqa: E402
from db import build_views  # noqa: E402
from generate_data import generate  # noqa: E402


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    path = str(tmp_path_factory.mktemp("v") / "t.db")
    tables, report = clean(generate(42))
    write_db(tables, report, path)
    build_views(path)
    return path


@pytest.fixture
def con(db):
    c = sqlite3.connect(db)
    yield c
    c.close()


def total(con, sql):
    return con.execute(sql).fetchone()[0]


def test_month_sum_matches(con):
    assert round(total(con, "SELECT SUM(ventes) FROM v_ventes_mois"), 2) == round(
        total(con, "SELECT SUM(montant) FROM ventes"), 2)


def test_eleven_months(con):
    assert total(con, "SELECT COUNT(*) FROM v_ventes_mois") == 11


def test_top_product_is_zit(con):
    assert total(con, "SELECT produit FROM v_top_produits LIMIT 1").startswith("Zit")


def test_parts_sum_to_one(con):
    assert abs(total(con, "SELECT SUM(part) FROM v_top_clients") - 1) < 1e-6


def test_seven_days(con):
    assert total(con, "SELECT COUNT(*) FROM v_jour_semaine") == 7


def test_four_cities(con):
    assert total(con, "SELECT COUNT(*) FROM v_villes") == 4


def test_credit_only_carnet(con):
    assert round(total(con, "SELECT SUM(ventes_carnet) FROM v_credit"), 2) == round(
        total(con, "SELECT SUM(montant) FROM ventes WHERE paiement = 'carnet'"), 2)


def test_build_views_twice(db):
    build_views(db)
    build_views(db)
