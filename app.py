"""Hanout El Haj — 2026 sales dashboard (Streamlit).

Run: streamlit run app.py
"""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

import queries as q
from clean import DB_PATH, clean, write_db
from db import build_views
from generate_data import RAW_PATH

st.set_page_config(page_title="Hanout El Haj — Sales", page_icon="🛒", layout="wide")
DB = str(DB_PATH)


@st.cache_resource
def ensure_db() -> str:
    """Build the database from the raw CSV if it is not there yet (e.g. on first deploy)."""
    if not Path(DB).exists():
        raw = pd.read_csv(RAW_PATH, dtype=str, keep_default_na=False)
        tables, report = clean(raw)
        write_db(tables, report, DB)
        build_views(DB)
    return DB


def dh(x: float) -> str:
    return f"{x:,.0f} DH".replace(",", " ")


ensure_db()
st.title("Hanout El Haj — 2026 Sales Dashboard")
st.caption("A small grocery shop in Oujda · January to November 2026")

all_months, all_cities = q.options(DB)
with st.sidebar:
    st.header("Filters")
    mois = st.multiselect("Months", all_months, placeholder="All months")
    city = st.selectbox("City", ["All cities"] + all_cities)
ville = None if city == "All cities" else city
f = {"mois": mois or None, "ville": ville}

k = q.kpis(DB, **f)
if k["commandes"] == 0:
    st.info("No sales for this filter")
else:
    # 2 x 2 so full amounts stay readable on narrow screens
    c1, c2 = st.columns(2)
    c3, c4 = st.columns(2)
    c1.metric("Revenue", dh(k["ca"]))
    c2.metric("Orders", f"{k['commandes']:,}".replace(",", " "))
    c3.metric("Average basket", dh(k["panier_moyen"]))
    c4.metric("Credit sales (carnet)", dh(k["ventes_carnet"]))

    m = q.ventes_par_mois(DB, **f)
    st.plotly_chart(px.line(m, x="mois", y="ventes", markers=True, title="Revenue per month",
                            labels={"mois": "Month", "ventes": "Revenue (DH)"}), use_container_width=True)

    left, right = st.columns(2)
    p = q.top_produits(DB, **f)
    left.plotly_chart(px.bar(p.sort_values("ventes"), x="ventes", y="produit", orientation="h",
                             title="Top 10 products", labels={"ventes": "Revenue (DH)", "produit": ""}),
                      use_container_width=True)
    c = q.top_clients(DB, **f)
    right.plotly_chart(px.bar(c.sort_values("ventes"), x="ventes", y="client", orientation="h",
                              title="Top 10 clients", hover_data=["ville"],
                              labels={"ventes": "Revenue (DH)", "client": ""}),
                       use_container_width=True)

    v = q.ventes_par_ville(DB, **f)
    st.plotly_chart(px.bar(v, x="ville", y="ventes", title="Revenue per city", hover_data=["clients"],
                           labels={"ville": "City", "ventes": "Revenue (DH)"}), use_container_width=True)

st.subheader("Data cleaning")
st.caption("What happened to the raw CSV before the analysis.")
st.dataframe(q.cleaning_report(DB).rename(columns={"etape": "step", "lignes": "rows"}),
             hide_index=True, use_container_width=True)

st.divider()
st.caption("Synthetic data generated for a portfolio project")
