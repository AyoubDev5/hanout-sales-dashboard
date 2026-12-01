import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from clean import clean, normalize_city, normalize_product, parse_date, parse_price  # noqa: E402
from generate_data import generate  # noqa: E402


@pytest.mark.parametrize("s,exp", [
    ("2026-03-05", "2026-03-05"), ("05/03/2026", "2026-03-05"), ("5 mars 2026", "2026-03-05"),
    ("5 août 2026", "2026-08-05"), ("12 févr. 2026", "2026-02-12"), ("1er mars 2026", "2026-03-01"),
])
def test_parse_date(s, exp):
    assert parse_date(s) == pd.Timestamp(exp)


def test_parse_date_bad():
    assert pd.isna(parse_date("hier"))


@pytest.mark.parametrize("s,exp", [
    ("45", 45.0), ("45 DH", 45.0), ("45,50", 45.5), ("45,50 DH", 45.5), (" 45 dh ", 45.0),
])
def test_parse_price(s, exp):
    assert parse_price(s) == exp


@pytest.mark.parametrize("s", ["Atay (1kg)", "atay 1kg", "ATAY", " Atay"])
def test_product_variants(s):
    assert normalize_product(s) == "Atay (1kg)"


def test_unknown_product():
    assert normalize_product("Fanta 1L") is None


@pytest.mark.parametrize("s", ["Oujda", "oujda ", "OUJDA", "وجدة"])
def test_city(s):
    assert normalize_city(s) == "Oujda"


def test_clean_end_to_end():
    raw = generate(42)
    t, rep = clean(raw)
    v = t["ventes"]
    # two real sales can look the same (same client, product, day); copies share an id
    assert not v["id_vente"].duplicated().any()
    assert not t["retours"]["id_vente"].isin(v["id_vente"]).any()
    assert v["jour"].between("2026-01-01", "2026-11-30").all()
    assert (v["quantite"] > 0).all() and (v["quantite"] < 999).all()
    assert v["produit_id"].isin(t["produits"]["id"]).all()
    removed = rep.loc[rep["type"] == "removed", "lignes"].sum()
    assert len(raw) == len(v) + len(t["retours"]) + removed


def test_unknown_product_reported():
    raw = generate(42)
    raw.loc[0, "produit"] = "Fanta 1L"
    _, rep = clean(raw)
    assert rep.set_index("etape").loc["unknown product", "lignes"] >= 1
