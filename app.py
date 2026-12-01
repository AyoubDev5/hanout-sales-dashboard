"""Hanout El Haj — 2026 sales dashboard (Streamlit).

Run: streamlit run app.py

This file is the app shell: sidebar (logo, pages, filters) + navigation.
Each page lives in views/. Shared look lives in ui.py.
"""

from pathlib import Path

import streamlit as st

import db
import queries as q
import ui
from clean import DB_PATH

ROOT = Path(__file__).parent
st.set_page_config(page_title="Hanout El Haj — Sales", page_icon=":material/storefront:", layout="wide")
ui.inject_css()
DB = str(DB_PATH)


@st.cache_resource
def ensure_db(path: str) -> str:
    """Build the database on first run (e.g. first deploy) and make sure the views exist."""
    return db.ensure_db(path)


ensure_db(DB)
st.session_state["db"] = DB

pages = [
    st.Page("views/overview.py", title="Overview", icon=":material/space_dashboard:", default=True),
    st.Page("views/products.py", title="Products", icon=":material/inventory_2:"),
    st.Page("views/clients.py", title="Clients", icon=":material/group:"),
    st.Page("views/cleaning.py", title="Data cleaning", icon=":material/cleaning_services:"),
]

st.logo(str(ROOT / "assets" / "logo.png"), size="large")

nav = st.navigation(pages, position="sidebar")

with st.sidebar:
    all_months, all_cities = q.options(DB)
    st.markdown('<p class="side-label">Filters</p>', unsafe_allow_html=True)
    mois = st.multiselect("Months", all_months, format_func=ui.month_label, placeholder="All months",
                          key="f_mois")
    city = st.selectbox("City", ["All cities"] + all_cities, key="f_city")
    st.session_state["filters"] = {"mois": mois or None, "ville": None if city == "All cities" else city}
    st.markdown('<p class="side-note"><b>Synthetic data</b> generated for a portfolio project. '
                'Built with pandas, SQLite and Streamlit.</p>', unsafe_allow_html=True)

nav.run()
