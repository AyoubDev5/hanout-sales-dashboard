import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from generate_data import generate  # noqa: E402


def test_same_seed_same_data():
    assert generate(42).equals(generate(42))


def test_columns_exact():
    assert list(generate(42).columns) == [
        "id_vente", "date", "client", "ville", "produit", "quantite", "prix_unitaire", "paiement",
    ]


def test_size_includes_duplicates():
    df = generate(42, 5000)
    assert 5100 <= len(df) <= 5250  # ~3% exact duplicates added
    assert df.duplicated().sum() >= 100


def test_all_mess_present():
    df = generate(42)
    d = df["date"]
    assert d.str.match(r"^\d{4}-\d{2}-\d{2}$").any()
    assert d.str.match(r"^\d{2}/\d{2}/\d{4}$").any()
    assert d.str.contains(r"[a-zéû]", regex=True).any()  # '5 mars 2026'
    assert df["produit"].isin(["atay 1kg", "ATAY", " Atay"]).any()
    assert df["ville"].isin(["oujda ", "OUJDA", "وجدة"]).any()
    assert df["prix_unitaire"].str.contains("DH").any() and df["prix_unitaire"].str.contains(",").any()
    assert (df["quantite"] == "").any() and (df["client"] == "").any()
    assert df["quantite"].str.startswith("-").any() and (df["quantite"] == "999").any()
    assert (df["client"].str.lower() == "test").any()


def test_business_patterns():
    df = generate(42)
    iso = df[df["date"].str.match(r"^\d{4}-\d{2}-\d{2}$")]
    assert iso["date"].str[:7].between("2026-01", "2026-11").all()
    assert df["paiement"].isin(["cash", "carnet"]).all()
