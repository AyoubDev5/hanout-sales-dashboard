"""Hanout El Haj — 2026 sales dashboard (Streamlit).

Run: streamlit run app.py
"""

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import db
import queries as q
from clean import DB_PATH
from generate_data import RAMADAN_2026

st.set_page_config(page_title="Hanout El Haj — Sales", page_icon="🛒", layout="wide")
DB = str(DB_PATH)

# ---- design tokens (brand: Code w Atay — dark teal, atay amber, mint) ----
# Chart colors validated for the dark surface (dataviz validator: lightness band,
# CVD separation, normal-vision floor, contrast >= 3:1 all pass).
SURFACE = "#132b31"
INK, INK_2, MUTED = "#f0efec", "#c3c2b7", "#8fa3a6"
GRID, AXIS = "#21414a", "#2d525c"
SERIES = "#c97f1c"     # revenue (amber)
SERIES_MUTED = "#6b5230"  # same hue, recessive (non-highlighted bars)
ACCENT = "#7ee8b5"     # brand mint, for text accents only
TYPE_COLORS = {"removed": "#c97f1c", "fixed": "#26a67b", "moved": "#4a86dc"}

st.markdown(f"""
<style>
.block-container {{ padding-top: 2.2rem; max-width: 1200px; }}
h1, h2, h3 {{ letter-spacing: -0.01em; }}
.hero {{ display: flex; align-items: center; gap: 14px; flex-wrap: wrap; margin-bottom: .2rem; }}
.hero h1 {{ font-size: 2rem; margin: 0; padding: 0; }}
.badge {{ font-size: .75rem; padding: 3px 10px; border-radius: 999px;
          border: 1px solid {AXIS}; color: {ACCENT}; white-space: nowrap; }}
.sub {{ color: {MUTED}; margin: 0 0 1.2rem 0; }}
[data-testid="stMetric"] {{ background: {SURFACE}; border-radius: 12px; padding: 14px 18px; }}
[data-testid="stMetricLabel"] p {{ color: {INK_2}; font-size: .85rem; }}
[data-testid="stMetricValue"] {{ font-size: 1.75rem; font-weight: 650; }}
[data-testid="stVerticalBlockBorderWrapper"] {{ background: {SURFACE}; border-color: {GRID} !important; border-radius: 12px; }}
.card-title {{ font-weight: 600; margin: .4rem 0 0 0; }}
.card-note {{ color: {MUTED}; font-size: .82rem; margin: 0 0 .2rem 0; }}
footer, #MainMenu {{ visibility: hidden; }}
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def ensure_db(path: str) -> str:
    """Build the database on first run (e.g. first deploy) and make sure the views exist."""
    return db.ensure_db(path)


def dh(x: float) -> str:
    return f"{x:,.0f} DH".replace(",", " ")


def style(fig: go.Figure, height: int = 320) -> go.Figure:
    """Shared chart look: transparent, recessive grid, no legend for single series."""
    fig.update_layout(
        height=height, margin=dict(l=8, r=16, t=8, b=8), showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=INK_2, size=13), hoverlabel=dict(bgcolor="#0e2126", font_color=INK),
        bargap=0.45, separators=". ",
    )
    fig.update_xaxes(gridcolor=GRID, linecolor=AXIS, zeroline=False, tickfont=dict(color=MUTED))
    fig.update_yaxes(gridcolor=GRID, linecolor=AXIS, zeroline=False, tickfont=dict(color=MUTED))
    return fig


def card(title: str, note: str = "") -> None:
    st.markdown(f'<p class="card-title">{title}</p>'
                + (f'<p class="card-note">{note}</p>' if note else ""), unsafe_allow_html=True)


def hbar(df, x: str, y: str, hover: str) -> go.Figure:
    d = df.sort_values(x)
    fig = go.Figure(go.Bar(
        x=d[x], y=d[y], orientation="h", marker=dict(color=SERIES, cornerradius=4),
        text=[dh(v) for v in d[x]], textposition="outside", cliponaxis=False,
        textfont=dict(color=INK_2, size=12), hovertemplate=hover))
    fig = style(fig, height=max(260, 34 * len(d)))
    fig.update_xaxes(showgrid=False, showticklabels=False)
    fig.update_yaxes(showgrid=False)
    fig.update_layout(margin=dict(l=8, r=80, t=8, b=8), bargap=0.3)
    return fig


ensure_db(DB)

# ---- header + filters ----
st.markdown('<div class="hero"><h1>Hanout El Haj — 2026 Sales Dashboard</h1>'
            '<span class="badge">Synthetic data · portfolio project</span></div>'
            '<p class="sub">A small grocery shop in Oujda · January to November 2026</p>',
            unsafe_allow_html=True)

all_months, all_cities = q.options(DB)
month_names = {m: f"{['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][int(m[5:]) - 1]} {m[:4]}"
               for m in all_months}
f1, f2 = st.columns([3, 1])
mois = f1.multiselect("Months", all_months, format_func=month_names.get, placeholder="All months")
city = f2.selectbox("City", ["All cities"] + all_cities)
ville = None if city == "All cities" else city
f = {"mois": mois or None, "ville": ville}

tab_sales, tab_clean = st.tabs(["📊 Sales", "🧹 Data cleaning"])

with tab_sales:
    k = q.kpis(DB, **f)
    if k["commandes"] == 0:
        st.info("No sales for this filter")
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Gross sales", dh(k["ca"]), help="Before returns. One sale line = one product sold.")
        c2.metric("Sales lines", f"{k['commandes']:,}".replace(",", " "))
        c3.metric("Average sale", dh(k["panier_moyen"]), help="Gross sales ÷ sales lines.")
        c4.metric("Credit sales (carnet)", dh(k["ventes_carnet"]),
                  help=f"{k['ventes_carnet'] / k['ca'] * 100:.1f}% of gross sales. "
                       "No repayment data, so this is not 'unpaid'.")

        # monthly revenue, Ramadan shaded
        m = q.ventes_par_mois(DB, **f)
        m["label"] = m["mois"].map(month_names)
        box = st.container(border=True)
        box.markdown('<p class="card-title">Revenue per month</p><p class="card-note">Shaded: Ramadan 2026 (19 Feb – 19 Mar)</p>', unsafe_allow_html=True)
        fig = go.Figure(go.Scatter(
            x=m["mois"] + "-15", y=m["ventes"], mode="lines+markers",
            line=dict(color=SERIES, width=2.5), marker=dict(size=8, color=SERIES, line=dict(color=SURFACE, width=2)),
            customdata=m[["label", "commandes"]],
            hovertemplate="<b>%{customdata[0]}</b><br>%{y:,.0f} DH<br>%{customdata[1]} sales lines<extra></extra>"))
        fig.add_vrect(x0=RAMADAN_2026[0], x1=RAMADAN_2026[1], fillcolor=ACCENT, opacity=0.08, line_width=0,
                      annotation_text="Ramadan", annotation_position="top left",
                      annotation_font=dict(color=ACCENT, size=12))
        fig = style(fig, height=330)
        fig.update_xaxes(tickformat="%b", tickangle=0, showgrid=False, range=["2026-01-01", "2026-11-30"])
        fig.update_yaxes(ticksuffix=" DH", tickformat=",.0f", rangemode="tozero")
        box.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

        left, right = st.columns(2)
        with left.container(border=True):
            card("Top 10 products", "Revenue per product")
            st.plotly_chart(hbar(q.top_produits(DB, **f), "ventes", "produit",
                                 "<b>%{y}</b><br>%{x:,.0f} DH<extra></extra>"),
                            width="stretch", config={"displayModeBar": False})
        with right.container(border=True):
            card("Top 10 clients", "Revenue per client")
            st.plotly_chart(hbar(q.top_clients(DB, **f), "ventes", "client",
                                 "<b>%{y}</b><br>%{x:,.0f} DH<extra></extra>"),
                            width="stretch", config={"displayModeBar": False})

        left, right = st.columns(2)
        with left.container(border=True):
            v = q.ventes_par_ville(DB, **f)
            card("Revenue per city", "Hover for the number of named clients")
            fig = go.Figure(go.Bar(
                x=v["ville"], y=v["ventes"], marker=dict(color=SERIES, cornerradius=4),
                customdata=v["clients"],
                hovertemplate="<b>%{x}</b><br>%{y:,.0f} DH<br>%{customdata} named clients<extra></extra>"))
            fig = style(fig, height=300)
            fig.update_yaxes(ticksuffix=" DH", tickformat=",.0f")
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        with right.container(border=True):
            d = q.ventes_par_jour(DB, **f)
            best = d.loc[d["ventes"].idxmax(), "jour_nom"]
            card("Revenue by weekday", f"Best day: {best}")
            fig = go.Figure(go.Bar(
                x=d["jour_nom"].str[:3], y=d["ventes"],
                marker=dict(color=[SERIES if v == d["ventes"].max() else SERIES_MUTED for v in d["ventes"]],
                            cornerradius=4),
                customdata=d["jour_nom"], hovertemplate="<b>%{customdata}</b><br>%{y:,.0f} DH<extra></extra>"))
            fig = style(fig, height=300)
            fig.update_yaxes(ticksuffix=" DH", tickformat=",.0f")
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

with tab_clean:
    rep = q.cleaning_report(DB)
    removed = int(rep.loc[rep["type"] == "removed", "lignes"].sum())
    moved = int(rep.loc[rep["type"] == "moved", "lignes"].sum())
    fixed = int(rep.loc[rep["type"] == "fixed", "lignes"].sum())
    st.markdown('<p class="sub">What happened to the raw CSV before the analysis. '
                'Filters do not apply here.</p>', unsafe_allow_html=True)
    a, b, c = st.columns(3)
    a.metric("Rows removed", f"{removed}", help="Duplicates, test rows, empty or impossible quantities.")
    b.metric("Rows moved to returns", f"{moved}")
    c.metric("Values fixed", f"{fixed:,}".replace(",", " "), help="Dates, spellings, prices, empty client names.")

    shown = rep[rep["lignes"] > 0].sort_values("lignes")
    card("Rows touched per cleaning step", "Color = what happened to the row")
    fig = go.Figure()
    for kind, color in TYPE_COLORS.items():
        part = shown[shown["type"] == kind]
        fig.add_bar(x=part["lignes"], y=part["etape"], orientation="h", name=kind,
                    marker=dict(color=color, cornerradius=4), text=part["lignes"], textposition="outside",
                    cliponaxis=False, textfont=dict(color=INK_2), customdata=part["decision"],
                    hovertemplate="<b>%{y}</b> · " + kind + "<br>%{x} rows<br>%{customdata}<extra></extra>")
    fig = style(fig, height=380)
    fig.update_layout(showlegend=True, legend=dict(orientation="h", y=1.08, x=0, font=dict(color=INK_2)),
                      margin=dict(l=8, r=60, t=30, b=8), barmode="overlay")
    fig.update_xaxes(showgrid=False, showticklabels=False)
    fig.update_yaxes(categoryorder="array", categoryarray=list(shown["etape"]))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    with st.expander("Table view"):
        st.dataframe(rep.rename(columns={"etape": "step", "lignes": "rows"}), hide_index=True, width="stretch")

st.caption("Synthetic data generated for a portfolio project · built with pandas, SQLite and Streamlit")
