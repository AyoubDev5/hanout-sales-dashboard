"""Hanout El Haj — 2026 sales dashboard (Streamlit).

Run: streamlit run app.py

Design: ui-ux-pro-max design system (dense dashboard, Fira Sans / Fira Code, subtle glass
cards, no emoji icons) in the Code w Atay brand colors. KPI cards adapted from the
21st.dev "Insight Cards" pattern (label, value, monthly spark bars, change, note).
"""

import html

import plotly.graph_objects as go
import streamlit as st

import db
import queries as q
from clean import DB_PATH
from generate_data import RAMADAN_2026

st.set_page_config(page_title="Hanout El Haj — Sales", page_icon=":material/storefront:", layout="wide")
DB = str(DB_PATH)

# ---- design tokens (brand: Code w Atay — dark teal, atay amber, mint) ----
# Chart colors validated for the dark surface with the dataviz validator
# (lightness band, CVD separation, normal-vision floor, contrast >= 3:1).
BG, SURFACE = "#0e2126", "#132b31"
INK, INK_2, MUTED = "#f0efec", "#c3c2b7", "#8fa3a6"
GRID, AXIS = "#21414a", "#2d525c"
SERIES = "#c97f1c"         # revenue (amber)
SERIES_MUTED = "#6b5230"   # same hue, recessive
ACCENT = "#7ee8b5"         # brand mint (text accents, not data)
UP, DOWN = "#4ade80", "#f87171"  # deltas: always with arrow + sign, never color alone
TYPE_COLORS = {"removed": "#c97f1c", "fixed": "#26a67b", "moved": "#4a86dc"}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fira+Code:wght@500;600&family=Fira+Sans:wght@400;500;600;700&display=swap');
/* Fira Sans everywhere except icon glyphs (material icons need their own font) */
.stApp, .stApp *:not([data-testid="stIconMaterial"]):not(code):not(.kpi-value):not(.kpi-delta) {{ font-family: 'Fira Sans', system-ui, sans-serif; }}
.block-container {{ padding-top: 3.4rem; max-width: 1240px; }}
.hero {{ display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }}
.hero h1 {{ font-size: 1.9rem; font-weight: 700; margin: 0; padding: 0; letter-spacing: -0.02em; }}
.badge {{ font-size: .75rem; padding: 3px 10px; border-radius: 999px; white-space: nowrap;
          border: 1px solid rgba(126,232,181,.35); color: {ACCENT}; background: rgba(126,232,181,.06); }}
.sub {{ color: {MUTED}; margin: .25rem 0 1rem 0; font-size: .95rem; }}

/* KPI cards (21st.dev Insight Cards pattern) */
.kpi-grid {{ display: grid; gap: 12px; grid-template-columns: repeat(4, minmax(0, 1fr)); margin: .25rem 0 1rem 0; }}
.kpi-grid.three {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
@media (max-width: 900px) {{ .kpi-grid, .kpi-grid.three {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
@media (max-width: 520px) {{ .kpi-grid, .kpi-grid.three {{ grid-template-columns: 1fr; }} }}
.kpi {{ background: linear-gradient(180deg, rgba(255,255,255,.035), rgba(255,255,255,.01)), {SURFACE};
        border: 1px solid rgba(255,255,255,.08); border-radius: 14px; padding: 14px 16px;
        transition: border-color 150ms ease; }}
.kpi:hover {{ border-color: rgba(255,255,255,.18); }}
.kpi-top {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; }}
.kpi p.kpi-label {{ color: {INK_2}; font-size: .82rem !important; font-weight: 500; margin: 0; line-height: 1.3; }}
.kpi p.kpi-value {{ font-family: 'Fira Code', ui-monospace, monospace; font-size: 1.5rem !important; font-weight: 600; line-height: 1.2; white-space: nowrap;
              color: {INK}; margin: 4px 0 0 0; letter-spacing: -0.02em; font-variant-numeric: tabular-nums; }}
.kpi-value .unit {{ font-size: .9rem; color: {INK_2}; margin-left: 4px; font-weight: 500; }}
.kpi-top > div:first-child {{ min-width: 0; }}
.spark {{ display: flex; align-items: flex-end; gap: 2px; height: 36px; flex-shrink: 0; padding-top: 2px; }}
.spark span {{ display: block; width: 4px; border-radius: 2px; background: rgba(255,255,255,.28); }}
.spark span.last {{ background: {SERIES}; }}
.kpi p.kpi-delta {{ font-family: 'Fira Code', monospace; font-size: .78rem !important; margin: 6px 0 0 0; }}
.kpi-delta.up {{ color: {UP}; }} .kpi-delta.down {{ color: {DOWN}; }} .kpi-delta.flat {{ color: {MUTED}; }}
.kpi p.kpi-note {{ color: {MUTED}; font-size: .8rem !important; line-height: 1.45; margin: 8px 0 0 0; padding-top: 8px;
             border-top: 1px solid rgba(255,255,255,.06); }}
@media (prefers-reduced-motion: no-preference) {{
  .spark span {{ animation: grow 420ms cubic-bezier(.23,1,.32,1) both; transform-origin: bottom; }}
  @keyframes grow {{ from {{ transform: scaleY(.2); opacity: .4 }} to {{ transform: none; opacity: 1 }} }}
}}

/* chart cards */
[data-testid="stVerticalBlockBorderWrapper"] {{ background: {SURFACE}; border-color: rgba(255,255,255,.08) !important;
    border-radius: 14px; transition: border-color 150ms ease; }}
[data-testid="stVerticalBlockBorderWrapper"]:hover {{ border-color: rgba(255,255,255,.16) !important; }}
.card-title {{ font-weight: 600; font-size: 1rem; margin: .2rem 0 0 0; color: {INK}; }}
.card-note {{ color: {MUTED}; font-size: .82rem; margin: 0 0 .2rem 0; }}
*:focus-visible {{ outline: 2px solid {ACCENT} !important; outline-offset: 2px; }}
footer, #MainMenu {{ visibility: hidden; }}
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def ensure_db(path: str) -> str:
    """Build the database on first run (e.g. first deploy) and make sure the views exist."""
    return db.ensure_db(path)


def dh(x: float) -> str:
    return f"{x:,.0f} DH".replace(",", " ")


def num(x: float) -> str:
    return f"{x:,.0f}".replace(",", " ")


def month_label(m: str) -> str:
    return f"{MONTHS[int(m[5:]) - 1]} {m[:4]}"


def kpi_html(label: str, value: str, spark: list[float] | None = None, change: float | None = None,
             change_vs: str = "", note: str = "", neutral: bool = False) -> str:
    """One KPI card: label, value, optional monthly spark bars, change and note."""
    bars = ""
    if spark:
        top = max(spark) or 1
        bars = '<span class="spark" aria-hidden="true">' + "".join(
            f'<span class="{"last" if i == len(spark) - 1 else ""}" '
            f'style="height:{max(12, v / top * 100):.0f}%;animation-delay:{i * 30}ms"></span>'
            for i, v in enumerate(spark)) + "</span>"
    delta = ""
    if change is not None:
        kind = "up" if change > 0.5 else "down" if change < -0.5 else "flat"
        arrow = {"up": "▲", "down": "▼", "flat": "■"}[kind]
        color_kind = "flat" if neutral else kind  # neutral: up/down is not good/bad here
        delta = f'<p class="kpi-delta {color_kind}">{arrow} {change:+.1f}% {html.escape(change_vs)}</p>'
    note_html = f'<p class="kpi-note">{html.escape(note)}</p>' if note else ""
    unit = ""
    if value.endswith(" DH"):  # smaller unit so the number stays on one line
        value, unit = value[:-3], '<span class="unit">DH</span>'
    value = value.replace(" ", " ") + unit  # narrow space between thousands (mono font)
    return (f'<div class="kpi"><div class="kpi-top"><div><p class="kpi-label">{html.escape(label)}</p>'
            f'<p class="kpi-value">{value}</p></div>{bars}</div>{delta}{note_html}</div>')


def kpi_grid(cards: list[str], cls: str = "") -> None:
    st.markdown(f'<div class="kpi-grid {cls}">{"".join(cards)}</div>', unsafe_allow_html=True)


def style(fig: go.Figure, height: int = 320) -> go.Figure:
    """Shared chart look: transparent, recessive grid, no legend for single series."""
    fig.update_layout(
        height=height, margin=dict(l=8, r=16, t=8, b=8), showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Fira Sans, system-ui, sans-serif", color=INK_2, size=13),
        hoverlabel=dict(bgcolor=BG, bordercolor=AXIS, font=dict(color=INK, family="Fira Sans")),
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
        textfont=dict(color=INK_2, size=12, family="Fira Code"), hovertemplate=hover))
    fig = style(fig, height=max(260, 34 * len(d)))
    fig.update_xaxes(showgrid=False, showticklabels=False)
    fig.update_yaxes(showgrid=False)
    fig.update_layout(margin=dict(l=8, r=84, t=8, b=8), bargap=0.3)
    return fig


CHART_CONFIG = {"displayModeBar": False}
ensure_db(DB)

# ---- header + filters ----
st.markdown('<div class="hero"><h1>Hanout El Haj — 2026 Sales</h1>'
            '<span class="badge">Synthetic data · portfolio project</span></div>'
            '<p class="sub">A small grocery shop in Oujda · January to November 2026</p>',
            unsafe_allow_html=True)

all_months, all_cities = q.options(DB)
f1, f2 = st.columns([3, 1])
mois = f1.multiselect("Months", all_months, format_func=month_label, placeholder="All months")
city = f2.selectbox("City", ["All cities"] + all_cities)
ville = None if city == "All cities" else city
f = {"mois": mois or None, "ville": ville}

tab_sales, tab_clean = st.tabs([":material/bar_chart: Sales", ":material/cleaning_services: Data cleaning"])

with tab_sales:
    k = q.kpis(DB, **f)
    if k["commandes"] == 0:
        st.info("No sales for this filter", icon=":material/filter_alt_off:")
    else:
        m = q.ventes_par_mois(DB, **f)
        m["moyen"] = m["ventes"] / m["commandes"]
        cmp_ok = len(m) >= 2

        def change(col: str):
            if not cmp_ok or m[col].iloc[-2] == 0:
                return None
            return (m[col].iloc[-1] / m[col].iloc[-2] - 1) * 100

        vs = f"{MONTHS[int(m['mois'].iloc[-1][5:]) - 1]} vs {MONTHS[int(m['mois'].iloc[-2][5:]) - 1]}" if cmp_ok else ""
        best = m.loc[m["ventes"].idxmax()]
        kpi_grid([
            kpi_html("Gross sales", dh(k["ca"]), list(m["ventes"]), change("ventes"), vs,
                     f"Best month: {month_label(best['mois'])} ({dh(best['ventes'])}). Before returns."),
            kpi_html("Sales lines", num(k["commandes"]), list(m["commandes"]), change("commandes"), vs,
                     "One line = one product sold."),
            kpi_html("Average sale", dh(k["panier_moyen"]), list(m["moyen"]), change("moyen"), vs,
                     "Gross sales ÷ sales lines."),
            kpi_html("Credit sales (carnet)", dh(k["ventes_carnet"]), list(m["carnet"]), change("carnet"), vs,
                     f"{k['ventes_carnet'] / k['ca'] * 100:.1f}% of sales. No repayment data: not 'unpaid'.",
                     neutral=True),
        ])

        # monthly revenue, Ramadan shaded
        with st.container(border=True):
            card("Revenue per month", "Shaded: Ramadan 2026 (19 Feb – 19 Mar)")
            m["label"] = m["mois"].map(month_label)
            fig = go.Figure(go.Scatter(
                x=m["mois"] + "-15", y=m["ventes"], mode="lines+markers",
                line=dict(color=SERIES, width=2.5),
                marker=dict(size=8, color=SERIES, line=dict(color=SURFACE, width=2)),
                customdata=m[["label", "commandes"]],
                hovertemplate="<b>%{customdata[0]}</b><br>%{y:,.0f} DH<br>%{customdata[1]} sales lines<extra></extra>"))
            fig.add_vrect(x0=RAMADAN_2026[0], x1=RAMADAN_2026[1], fillcolor=ACCENT, opacity=0.08, line_width=0,
                          annotation_text="Ramadan", annotation_position="top left",
                          annotation_font=dict(color=ACCENT, size=12))
            fig = style(fig, height=320)
            fig.update_xaxes(tickformat="%b", tickangle=0, showgrid=False, range=["2026-01-01", "2026-11-30"])
            fig.update_yaxes(ticksuffix=" DH", tickformat=",.0f", rangemode="tozero")
            st.plotly_chart(fig, width="stretch", config=CHART_CONFIG)

        left, right = st.columns(2)
        with left.container(border=True):
            card("Top 10 products", "Revenue per product")
            st.plotly_chart(hbar(q.top_produits(DB, **f), "ventes", "produit",
                                 "<b>%{y}</b><br>%{x:,.0f} DH<extra></extra>"),
                            width="stretch", config=CHART_CONFIG)
        with right.container(border=True):
            card("Top 10 clients", "Revenue per client")
            st.plotly_chart(hbar(q.top_clients(DB, **f), "ventes", "client",
                                 "<b>%{y}</b><br>%{x:,.0f} DH<extra></extra>"),
                            width="stretch", config=CHART_CONFIG)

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
            st.plotly_chart(fig, width="stretch", config=CHART_CONFIG)
        with right.container(border=True):
            d = q.ventes_par_jour(DB, **f)
            best_day = d.loc[d["ventes"].idxmax(), "jour_nom"]
            card("Revenue by weekday", f"Best day: {best_day} (highlighted)")
            fig = go.Figure(go.Bar(
                x=d["jour_nom"].str[:3], y=d["ventes"],
                marker=dict(color=[SERIES if j == best_day else SERIES_MUTED for j in d["jour_nom"]],
                            cornerradius=4),
                customdata=d["jour_nom"], hovertemplate="<b>%{customdata}</b><br>%{y:,.0f} DH<extra></extra>"))
            fig = style(fig, height=300)
            fig.update_yaxes(ticksuffix=" DH", tickformat=",.0f")
            st.plotly_chart(fig, width="stretch", config=CHART_CONFIG)

with tab_clean:
    rep = q.cleaning_report(DB)
    removed = int(rep.loc[rep["type"] == "removed", "lignes"].sum())
    moved = int(rep.loc[rep["type"] == "moved", "lignes"].sum())
    fixed = int(rep.loc[rep["type"] == "fixed", "lignes"].sum())
    st.markdown('<p class="sub">What happened to the raw CSV before the analysis. '
                'The month and city filters do not apply here.</p>', unsafe_allow_html=True)
    kpi_grid([
        kpi_html("Rows removed", num(removed), note="Duplicates, test rows, empty or impossible quantities."),
        kpi_html("Rows moved to returns", num(moved), note="Negative quantities: goods brought back."),
        kpi_html("Values fixed", num(fixed), note="Dates, spellings, prices, empty client names."),
    ], "three")

    shown = rep[rep["lignes"] > 0].sort_values("lignes")
    with st.container(border=True):
        card("Rows touched per cleaning step", "Color = what happened to the row")
        fig = go.Figure()
        for kind, color in TYPE_COLORS.items():
            part = shown[shown["type"] == kind]
            fig.add_bar(x=part["lignes"], y=part["etape"], orientation="h", name=kind,
                        marker=dict(color=color, cornerradius=4), text=part["lignes"], textposition="outside",
                        cliponaxis=False, textfont=dict(color=INK_2, family="Fira Code"),
                        customdata=part["decision"],
                        hovertemplate="<b>%{y}</b> · " + kind + "<br>%{x} rows<br>%{customdata}<extra></extra>")
        fig = style(fig, height=380)
        fig.update_layout(showlegend=True, legend=dict(orientation="h", y=1.08, x=0, font=dict(color=INK_2)),
                          margin=dict(l=8, r=60, t=30, b=8), barmode="overlay")
        fig.update_xaxes(showgrid=False, showticklabels=False)
        fig.update_yaxes(showgrid=False, categoryorder="array", categoryarray=list(shown["etape"]))
        st.plotly_chart(fig, width="stretch", config=CHART_CONFIG)

    with st.expander("Table view", icon=":material/table:"):
        st.dataframe(rep.rename(columns={"etape": "step", "lignes": "rows"}), hide_index=True, width="stretch")

st.caption("Synthetic data generated for a portfolio project · pandas, SQLite, Streamlit")
