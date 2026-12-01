import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from clean import clean, write_db  # noqa: E402
from db import build_views  # noqa: E402
from generate_data import generate  # noqa: E402
from queries import (  # noqa: E402
    cleaning_report, kpis, options, top_clients, top_produits, ventes_par_mois, ventes_par_ville,
)


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    path = str(tmp_path_factory.mktemp("q") / "t.db")
    tables, report = clean(generate(42))
    write_db(tables, report, path)
    build_views(path)
    return path


def test_kpis_unfiltered_match_view(db):
    with sqlite3.connect(db) as con:
        expected = con.execute("SELECT SUM(ventes) FROM v_ventes_mois").fetchone()[0]
    assert round(kpis(db)["ca"], 2) == round(expected, 2)


def test_filter_city(db):
    assert 0 < kpis(db, ville="Nador")["ca"] < kpis(db)["ca"]


def test_filter_months(db):
    k = kpis(db, mois=["2026-03"])
    assert k["commandes"] == int(ventes_par_mois(db, mois=["2026-03"])["commandes"].iloc[0])


def test_empty_filter(db):
    k = kpis(db, mois=["2026-12"], ville="Nador")
    assert k["commandes"] == 0 and k["ca"] == 0 and k["panier_moyen"] == 0
    assert ventes_par_mois(db, mois=["2026-12"]).empty
    assert top_produits(db, mois=["2026-12"]).empty


def test_top_n(db):
    assert len(top_produits(db, n=5)) == 5
    assert len(top_clients(db, n=10)) == 10


def test_cities_and_report(db):
    assert len(ventes_par_ville(db)) == 4
    assert "etape" in cleaning_report(db).columns


def test_credit_par_client(db):
    from queries import credit_par_client
    c = credit_par_client(db, n=500)
    assert round(c["ventes_carnet"].sum(), 2) == round(kpis(db)["ventes_carnet"], 2)
    assert list(c["ventes_carnet"]) == sorted(c["ventes_carnet"], reverse=True)
    nador = credit_par_client(db, ville="Nador", n=500)
    assert round(nador["ventes_carnet"].sum(), 2) == round(kpis(db, ville="Nador")["ventes_carnet"], 2)
    assert (nador["ville"] == "Nador").all()
    assert len(credit_par_client(db)) == 10
    assert credit_par_client(db, mois=["2026-12"]).empty


def test_month_series_has_carnet(db):
    m = ventes_par_mois(db)
    assert round(m["carnet"].sum(), 2) == round(kpis(db)["ventes_carnet"], 2)


def test_ventes_par_jour(db):
    from queries import ventes_par_jour
    d = ventes_par_jour(db)
    assert list(d["jour_nom"]) == ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    assert round(d["ventes"].sum(), 2) == round(kpis(db)["ca"], 2)
    assert ventes_par_jour(db, mois=["2026-12"]).empty


def test_options(db):
    m, v = options(db)
    assert len(m) == 11 and sorted(v) == ["Berkane", "Nador", "Oujda", "Taourirt"]
