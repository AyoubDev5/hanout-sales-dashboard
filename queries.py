"""Read the SQL views with optional filters (months, city). Used by the dashboard.

All filters go through SQL parameters (?), never string formatting.
"""

import sqlite3

import pandas as pd


def _where(mois: list[str] | None, ville: str | None) -> tuple[str, list]:
    parts, params = [], []
    if mois:
        parts.append(f"mois IN ({', '.join('?' * len(mois))})")
        params += list(mois)
    if ville:
        parts.append("ville = ?")
        params.append(ville)
    return (" WHERE " + " AND ".join(parts)) if parts else "", params


def _read(db_path: str, sql: str, params: list | None = None) -> pd.DataFrame:
    with sqlite3.connect(db_path) as con:
        return pd.read_sql_query(sql, con, params=params or [])


def kpis(db_path: str, mois: list[str] | None = None, ville: str | None = None) -> dict:
    where, params = _where(mois, ville)
    row = _read(db_path, f"""
        SELECT COALESCE(SUM(montant), 0) AS ca,
               COUNT(*) AS commandes,
               COALESCE(SUM(CASE WHEN paiement = 'carnet' THEN montant END), 0) AS ventes_carnet
        FROM v_ventes{where}""", params).iloc[0]
    commandes = int(row["commandes"])
    ca = float(row["ca"])
    return {"ca": ca, "commandes": commandes,
            "panier_moyen": ca / commandes if commandes else 0.0,
            "ventes_carnet": float(row["ventes_carnet"])}


def ventes_par_mois(db_path: str, mois: list[str] | None = None, ville: str | None = None) -> pd.DataFrame:
    where, params = _where(mois, ville)
    return _read(db_path, f"""SELECT mois, SUM(montant) AS ventes, COUNT(*) AS commandes,
               COALESCE(SUM(CASE WHEN paiement = 'carnet' THEN montant END), 0) AS carnet
        FROM v_ventes{where} GROUP BY mois ORDER BY mois""", params)


def top_produits(db_path: str, mois: list[str] | None = None, ville: str | None = None,
                 n: int = 10) -> pd.DataFrame:
    where, params = _where(mois, ville)
    return _read(db_path, f"""SELECT produit, SUM(montant) AS ventes, SUM(quantite) AS quantite
        FROM v_ventes{where} GROUP BY produit ORDER BY ventes DESC LIMIT ?""", params + [n])


def top_clients(db_path: str, mois: list[str] | None = None, ville: str | None = None,
                n: int = 10) -> pd.DataFrame:
    where, params = _where(mois, ville)
    return _read(db_path, f"""SELECT client, ville, SUM(montant) AS ventes
        FROM v_ventes{where} GROUP BY client, ville ORDER BY ventes DESC LIMIT ?""", params + [n])


def credit_par_client(db_path: str, mois: list[str] | None = None, ville: str | None = None,
                      n: int = 10) -> pd.DataFrame:
    """Sales on the carnet per (client, city), biggest first."""
    where, params = _where(mois, ville)
    where = (where + " AND " if where else " WHERE ") + "paiement = 'carnet'"
    return _read(db_path, f"""SELECT client, ville, SUM(montant) AS ventes_carnet
        FROM v_ventes{where} GROUP BY client, ville ORDER BY ventes_carnet DESC LIMIT ?""", params + [n])


def ventes_par_ville(db_path: str, mois: list[str] | None = None, ville: str | None = None) -> pd.DataFrame:
    where, params = _where(mois, ville)
    return _read(db_path, f"""SELECT ville, SUM(montant) AS ventes,
        COUNT(DISTINCT CASE WHEN client <> 'unknown' THEN client END) AS clients
        FROM v_ventes{where} GROUP BY ville ORDER BY ventes DESC""", params)


_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def ventes_par_jour(db_path: str, mois: list[str] | None = None, ville: str | None = None) -> pd.DataFrame:
    """Revenue per weekday, Monday first."""
    where, params = _where(mois, ville)
    d = _read(db_path, f"""SELECT CAST(strftime('%w', jour) AS INTEGER) AS w, SUM(montant) AS ventes
        FROM v_ventes{where} GROUP BY w""", params)
    d["jour_nom"] = d["w"].map(lambda w: _DAYS[(w - 1) % 7])  # sqlite: 0 = Sunday
    d["ordre"] = (d["w"] - 1) % 7
    return d.sort_values("ordre")[["jour_nom", "ventes"]].reset_index(drop=True)


def cleaning_report(db_path: str) -> pd.DataFrame:
    return _read(db_path, "SELECT * FROM cleaning_report")


def options(db_path: str) -> tuple[list[str], list[str]]:
    months = _read(db_path, "SELECT DISTINCT mois FROM v_ventes ORDER BY mois")["mois"].tolist()
    cities = _read(db_path, "SELECT DISTINCT ville FROM v_ventes ORDER BY ville")["ville"].tolist()
    return months, cities
