"""Clean the messy Hanout El Haj CSV with pandas and load it into SQLite.

Every cleaning step writes one row to a report (step, rows, type, decision), so the
dashboard can show exactly what was removed, moved or fixed, and why.
"""

import re
import sqlite3
from pathlib import Path

import pandas as pd

from generate_data import CITIES, CITY_ARABIC, END, PRODUCTS, RAW_PATH, START

DB_PATH = Path(__file__).parent / "data" / "clean" / "hanout.db"

_FR_MONTHS = {
    "janvier": 1, "janv": 1, "fevrier": 2, "fevr": 2, "fev": 2, "mars": 3, "avril": 4, "avr": 4,
    "mai": 5, "juin": 6, "juillet": 7, "juil": 7, "aout": 8, "septembre": 9, "sept": 9,
    "octobre": 10, "oct": 10, "novembre": 11, "nov": 11, "decembre": 12, "dec": 12,
}
_ACCENTS = str.maketrans("éèêëàâäîïôöûüç", "eeeeaaaiioouuc")


def _key(s: str) -> str:
    """Letters and digits only, lower case: 'Atay (1kg)', 'atay 1kg' -> 'atay1kg'."""
    return re.sub(r"[^a-z0-9]", "", s.lower())


_PRODUCT_KEYS: dict[str, str] = {}
for _name in PRODUCTS:
    _PRODUCT_KEYS[_key(_name)] = _name
    _PRODUCT_KEYS[_key(_name.split(" (")[0])] = _name

_CITY_KEYS = {c.lower(): c for c in CITIES} | {ar: c for c, ar in CITY_ARABIC.items()}


def parse_date(s: str) -> pd.Timestamp:
    s = str(s).strip().lower()
    if m := re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", s):
        y, mo, d = m.groups()
    elif m := re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", s):
        d, mo, y = m.groups()
    elif m := re.fullmatch(r"(\d{1,2})(?:er)?\s+([a-zéèêûôîç]+)\.?\s+(\d{4})", s):
        d, name, y = m.groups()
        mo = _FR_MONTHS.get(name.translate(_ACCENTS))
        if mo is None:
            return pd.NaT
    else:
        return pd.NaT
    try:
        return pd.Timestamp(int(y), int(mo), int(d))
    except ValueError:
        return pd.NaT


def parse_price(s: str) -> float | None:
    s = str(s).strip().lower().replace("dh", "").strip().replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def normalize_product(s: str) -> str | None:
    return _PRODUCT_KEYS.get(_key(str(s)))


def normalize_city(s: str) -> str | None:
    return _CITY_KEYS.get(str(s).strip().lower())


def clean(raw: pd.DataFrame) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    df = raw.fillna("").astype(str).copy()
    report: list[dict] = []

    def log(step: str, rows: int, kind: str, decision: str) -> None:
        report.append({"etape": step, "lignes": int(rows), "type": kind, "decision": decision})

    def drop(mask: pd.Series, step: str, decision: str) -> None:
        nonlocal df
        log(step, mask.sum(), "removed", decision)
        df = df[~mask]

    drop(df.duplicated(), "duplicate rows", "Exact copies of another row: kept one, removed the rest.")
    drop(df["client"].str.strip().str.lower() == "test", "test rows",
         "Rows typed to try the sheet (client = 'test'): not real sales.")
    drop(df["quantite"].str.strip() == "", "empty quantity", "No quantity means no amount: removed.")

    qty = pd.to_numeric(df["quantite"], errors="coerce")
    drop(qty.isna() | (qty.abs() >= 100), "impossible quantity",
         "Quantity of 100+ (e.g. 999) in a small shop is a typing error: removed.")

    dates = df["date"].map(parse_date)
    bad_date = dates.isna() | (dates < START) | (dates > END)
    drop(bad_date, "unreadable date", "Date could not be read or is outside Jan-Nov 2026: removed.")
    dates = dates[~bad_date]

    products = df["produit"].map(normalize_product)
    drop(products.isna(), "unknown product", "Product not in the shop catalog: removed.")
    products = products.dropna()

    prices = df["prix_unitaire"].map(parse_price)
    drop(prices.isna(), "unreadable price", "Price could not be read as a number: removed.")
    prices = prices.dropna()

    cities = df["ville"].map(normalize_city)
    drop(cities.isna(), "unknown city", "City not one of Oujda, Berkane, Nador, Taourirt: removed.")
    cities = cities.dropna()

    log("date format", (~df["date"].str.fullmatch(r"\d{4}-\d{2}-\d{2}")).sum(), "fixed",
        "Dates like '05/03/2026' or '5 mars 2026' converted to 2026-03-05.")
    log("product spelling", (df["produit"] != products).sum(), "fixed",
        "Names like 'ATAY' or 'atay 1kg' mapped to 'Atay (1kg)'.")
    log("city spelling", (df["ville"] != cities).sum(), "fixed",
        "Names like 'OUJDA' or 'وجدة' mapped to 'Oujda'.")
    log("price as text", (~df["prix_unitaire"].str.fullmatch(r"\d+(\.\d+)?")).sum(), "fixed",
        "Prices like '45 DH' or '45,50' converted to numbers.")
    empty_client = df["client"].str.strip() == ""
    log("empty client", empty_client.sum(), "fixed", "Missing client name replaced by 'unknown'.")

    rows = pd.DataFrame({
        "id_vente": df["id_vente"].astype(int),
        "jour": dates.dt.strftime("%Y-%m-%d"),
        "client": df["client"].str.strip().where(~empty_client, "unknown"),
        "ville": cities,
        "produit": products,
        "quantite": pd.to_numeric(df["quantite"]).astype(int),
        "prix_unitaire": prices.astype(float),
        "paiement": df["paiement"].str.strip(),
    })

    produits = pd.DataFrame({"id": range(1, len(PRODUCTS) + 1), "nom": list(PRODUCTS),
                             "prix": list(PRODUCTS.values())})
    clients = (rows[["client", "ville"]].drop_duplicates().sort_values(["client", "ville"])
               .reset_index(drop=True).rename(columns={"client": "nom"}))
    clients.insert(0, "id", range(1, len(clients) + 1))

    rows = rows.merge(clients, left_on=["client", "ville"], right_on=["nom", "ville"])
    rows = rows.merge(produits[["id", "nom"]].rename(columns={"id": "produit_id", "nom": "produit"}),
                      on="produit")
    rows = rows.rename(columns={"id": "client_id"})
    rows["montant"] = rows["quantite"] * rows["prix_unitaire"]
    cols = ["id_vente", "jour", "client_id", "produit_id", "quantite", "prix_unitaire", "montant", "paiement"]
    rows = rows.sort_values("id_vente")[cols].reset_index(drop=True)

    is_return = rows["quantite"] < 0
    retours = rows[is_return].copy()
    retours["quantite"] = -retours["quantite"]
    retours["montant"] = -retours["montant"]
    log("returns", is_return.sum(), "moved",
        "Negative quantity = goods brought back: moved to the 'retours' table.")

    tables = {"clients": clients, "produits": produits,
              "ventes": rows[~is_return].reset_index(drop=True), "retours": retours.reset_index(drop=True)}
    return tables, pd.DataFrame(report)


def write_db(tables: dict[str, pd.DataFrame], report: pd.DataFrame, db_path: str) -> None:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as con:
        for name, table in tables.items():
            table.to_sql(name, con, if_exists="replace", index=False)
        report.to_sql("cleaning_report", con, if_exists="replace", index=False)


if __name__ == "__main__":
    raw = pd.read_csv(RAW_PATH, dtype=str, keep_default_na=False)
    tables, report = clean(raw)
    write_db(tables, report, str(DB_PATH))
    from db import build_views

    build_views(str(DB_PATH))
    print(report.to_string(index=False))
