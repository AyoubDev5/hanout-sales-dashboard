"""Shared look for every dashboard page: design tokens, CSS, KPI strip, chart helpers.

Design: "app with sidebar" layout. ui-ux-pro-max design system (dense dashboard,
Fira Sans / Fira Code, SVG icons, focus states, reduced motion) in the Code w Atay
brand colors. KPI cells follow the 21st.dev "Insight Cards" pattern.
"""

import html

import plotly.graph_objects as go
import streamlit as st

# ---- tokens ----
# Chart colors validated on the dark surface with the dataviz validator
# (lightness band, CVD separation, normal-vision floor, contrast >= 3:1).
BG, SIDEBAR, SURFACE, SURFACE_2 = "#101c20", "#0a1416", "#16272c", "#1b3036"
LINE = "#24393f"
INK, INK_2, MUTED = "#f0efec", "#c3c2b7", "#8fa3a6"
GRID, AXIS = "#21363c", "#2d4a52"
SERIES = "#c97f1c"         # money (amber)
SERIES_MUTED = "#5e4a2e"   # same hue, recessive
ACCENT = "#7ee8b5"         # brand mint (UI accents, not data)
UP, DOWN = "#4ade80", "#f87171"  # deltas always carry an arrow + sign
TYPE_COLORS = {"removed": "#c97f1c", "fixed": "#26a67b", "moved": "#4a86dc"}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
CHART_CONFIG = {"displayModeBar": False}

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fira+Code:wght@500;600&family=Fira+Sans:wght@400;500;600;700&display=swap');
.stApp, .stApp *:not([data-testid*="Icon"]):not([data-testid*="icon"]):not(code):not(.mono) {{ font-family: 'Fira Sans', system-ui, sans-serif; }}
.stApp {{ background: {BG}; }}
.block-container {{ padding-top: 2.6rem; max-width: 1280px; }}
[data-testid="stHeader"] {{ background: transparent; }}

/* sidebar */
[data-testid="stSidebar"] {{ background: {SIDEBAR}; border-right: 1px solid {LINE}; }}
[data-testid="stSidebarHeader"] img {{ height: 44px !important; width: auto; border-radius: 10px; }}
[data-testid="stSidebarNav"] a {{ border-radius: 8px; margin: 2px 0; transition: background 150ms ease; }}
[data-testid="stSidebarNav"] a:hover {{ background: rgba(255,255,255,.05); }}
[data-testid="stSidebarNav"] a[aria-current="page"] {{ background: rgba(201,127,28,.14); box-shadow: inset 3px 0 0 {SERIES}; }}
[data-testid="stSidebarNav"] a[aria-current="page"] span {{ color: #f3c27a !important; }}
.brand {{ display: flex; flex-direction: column; gap: 2px; margin: -.4rem 0 .6rem 0; }}
.brand b {{ font-size: 1.05rem; color: {INK}; }}
.brand span {{ font-size: .78rem; color: {MUTED}; }}
.side-label {{ font-size: .72rem; letter-spacing: .06em; text-transform: uppercase; color: {MUTED}; margin: .8rem 0 .2rem 0; }}
.side-note {{ font-size: .76rem; color: {MUTED}; line-height: 1.5; border-top: 1px solid {LINE}; padding-top: .8rem; margin-top: 1rem; }}
.side-note b {{ color: {ACCENT}; font-weight: 500; }}

/* page header */
.page-head {{ display: flex; justify-content: space-between; align-items: flex-end; gap: 12px; flex-wrap: wrap;
             border-bottom: 1px solid {LINE}; padding-bottom: .8rem; margin-bottom: 1rem; }}
.page-head h1 {{ font-size: 1.6rem; font-weight: 700; margin: 0; padding: 0; letter-spacing: -0.02em; }}
.page-head p {{ color: {MUTED}; margin: .2rem 0 0 0; font-size: .9rem; }}
.chips {{ display: flex; gap: 6px; flex-wrap: wrap; }}
.chip {{ font-size: .75rem; padding: 4px 10px; border-radius: 999px; border: 1px solid {LINE}; color: {INK_2};
         background: {SURFACE}; white-space: nowrap; }}

/* KPI strip: one panel, cells split by hairlines */
.kpi-strip {{ display: grid; grid-template-columns: repeat(var(--n, 4), minmax(0, 1fr)); background: {SURFACE};
              border: 1px solid {LINE}; border-radius: 12px; margin-bottom: 1rem; overflow: hidden; }}
.kpi {{ padding: 14px 18px; border-right: 1px solid {LINE}; transition: background 150ms ease; }}
.kpi:last-child {{ border-right: 0; }}
.kpi:hover {{ background: {SURFACE_2}; }}
@media (max-width: 900px) {{ .kpi-strip {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  .kpi:nth-child(2n) {{ border-right: 0; }} .kpi:nth-child(-n+2) {{ border-bottom: 1px solid {LINE}; }} }}
@media (max-width: 520px) {{ .kpi-strip {{ grid-template-columns: 1fr; }} .kpi {{ border-right: 0; border-bottom: 1px solid {LINE}; }} }}
.kpi-top {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; }}
.kpi-top > div:first-child {{ min-width: 0; }}
.kpi p.kpi-label {{ color: {INK_2}; font-size: .8rem !important; font-weight: 500; margin: 0; }}
.kpi p.kpi-value {{ font-family: 'Fira Code', ui-monospace, monospace !important; font-size: 1.45rem !important; font-weight: 600;
                    color: {INK}; margin: 4px 0 0 0; white-space: nowrap; letter-spacing: -0.02em; }}
.kpi-value .unit {{ font-size: .85rem; color: {INK_2}; margin-left: 4px; }}
.spark {{ display: flex; align-items: flex-end; gap: 2px; height: 34px; flex-shrink: 0; }}
.spark span {{ display: block; width: 4px; border-radius: 2px; background: rgba(255,255,255,.26); }}
.spark span.last {{ background: {SERIES}; }}
.kpi p.kpi-delta {{ font-family: 'Fira Code', monospace !important; font-size: .76rem !important; margin: 6px 0 0 0; }}
.kpi-delta.up {{ color: {UP}; }} .kpi-delta.down {{ color: {DOWN}; }} .kpi-delta.flat {{ color: {MUTED}; }}
.kpi p.kpi-note {{ color: {MUTED}; font-size: .78rem !important; line-height: 1.45; margin: 6px 0 0 0; }}
@media (prefers-reduced-motion: no-preference) {{
  .spark span {{ animation: grow 420ms cubic-bezier(.23,1,.32,1) both; transform-origin: bottom; }}
  @keyframes grow {{ from {{ transform: scaleY(.2); opacity: .4 }} to {{ transform: none; opacity: 1 }} }}
}}

/* panels (st.container(border=True)) */
[data-testid="stVerticalBlockBorderWrapper"] {{ background: {SURFACE}; border-color: {LINE} !important; border-radius: 12px; }}
.card-title {{ font-weight: 600; font-size: .98rem; margin: .1rem 0 0 0; color: {INK}; }}
.card-note {{ color: {MUTED}; font-size: .8rem; margin: 0 0 .2rem 0; }}
*:focus-visible {{ outline: 2px solid {ACCENT} !important; outline-offset: 2px; }}
footer, #MainMenu {{ visibility: hidden; }}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def dh(x: float) -> str:
    return f"{x:,.0f} DH".replace(",", " ")


def num(x: float) -> str:
    return f"{x:,.0f}".replace(",", " ")


def month_label(m: str) -> str:
    return f"{MONTHS[int(m[5:]) - 1]} {m[:4]}"


def page_header(title: str, subtitle: str, chips: list[str]) -> None:
    chip_html = "".join(f'<span class="chip">{html.escape(c)}</span>' for c in chips)
    st.markdown(f'<div class="page-head"><div><h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p></div>'
                f'<div class="chips">{chip_html}</div></div>', unsafe_allow_html=True)


def kpi_html(label: str, value: str, spark: list[float] | None = None, change: float | None = None,
             change_vs: str = "", note: str = "", neutral: bool = False) -> str:
    """One KPI cell: label, value, optional monthly spark bars, change vs previous month, note."""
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
        delta = (f'<p class="kpi-delta {"flat" if neutral else kind}">'
                 f'{arrow} {change:+.1f}% {html.escape(change_vs)}</p>')
    note_html = f'<p class="kpi-note">{html.escape(note)}</p>' if note else ""
    unit = ""
    if value.endswith(" DH"):
        value, unit = value[:-3], '<span class="unit">DH</span>'
    value = value.replace(" ", " ") + unit
    return (f'<div class="kpi"><div class="kpi-top"><div><p class="kpi-label">{html.escape(label)}</p>'
            f'<p class="kpi-value">{value}</p></div>{bars}</div>{delta}{note_html}</div>')


def kpi_strip(cells: list[str]) -> None:
    st.markdown(f'<div class="kpi-strip" style="--n:{len(cells)}">{"".join(cells)}</div>',
                unsafe_allow_html=True)


def card(title: str, note: str = "") -> None:
    st.markdown(f'<p class="card-title">{title}</p>'
                + (f'<p class="card-note">{note}</p>' if note else ""), unsafe_allow_html=True)


def style(fig: go.Figure, height: int = 320) -> go.Figure:
    """Shared chart look: transparent, recessive grid, single series = no legend."""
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


def hbar(df, x: str, y: str, hover: str, color: str = SERIES) -> go.Figure:
    d = df.sort_values(x)
    fig = go.Figure(go.Bar(
        x=d[x], y=d[y], orientation="h", marker=dict(color=color, cornerradius=4),
        text=[dh(v) for v in d[x]], textposition="outside", cliponaxis=False,
        textfont=dict(color=INK_2, size=12, family="Fira Code"), hovertemplate=hover))
    fig = style(fig, height=max(260, 32 * len(d)))
    fig.update_xaxes(showgrid=False, showticklabels=False)
    fig.update_yaxes(showgrid=False)
    fig.update_layout(margin=dict(l=8, r=84, t=8, b=8), bargap=0.3)
    return fig


def vbar(x, y, hover: str, colors=None, customdata=None, height: int = 300) -> go.Figure:
    fig = go.Figure(go.Bar(x=x, y=y, marker=dict(color=colors or SERIES, cornerradius=4),
                           customdata=customdata, hovertemplate=hover))
    fig = style(fig, height=height)
    fig.update_yaxes(ticksuffix=" DH", tickformat=",.0f")
    return fig


def filters() -> dict:
    """The month/city filters every page reads (set in the sidebar by app.py)."""
    return st.session_state.get("filters", {"mois": None, "ville": None})


def filter_chips(f: dict) -> list[str]:
    months = ", ".join(MONTHS[int(m[5:]) - 1] for m in f["mois"]) if f["mois"] else "Jan – Nov 2026"
    return [months, f["ville"] or "All cities"]
