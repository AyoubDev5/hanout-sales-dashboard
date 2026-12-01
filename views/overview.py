"""Overview page: KPIs, revenue per month (Ramadan shaded), cities, weekdays."""

import plotly.graph_objects as go
import streamlit as st

import queries as q
import ui
from generate_data import RAMADAN_2026

DB = st.session_state["db"]
f = ui.filters()
ui.page_header("Overview", "How the shop sold in 2026", ui.filter_chips(f))

k = q.kpis(DB, **f)
if k["commandes"] == 0:
    st.info("No sales for this filter", icon=":material/filter_alt_off:")
    st.stop()

m = q.ventes_par_mois(DB, **f)
m["moyen"] = m["ventes"] / m["commandes"]
cmp_ok = len(m) >= 2


def change(col: str):
    if not cmp_ok or m[col].iloc[-2] == 0:
        return None
    return (m[col].iloc[-1] / m[col].iloc[-2] - 1) * 100


vs = (f"{ui.MONTHS[int(m['mois'].iloc[-1][5:]) - 1]} vs {ui.MONTHS[int(m['mois'].iloc[-2][5:]) - 1]}"
      if cmp_ok else "")
best = m.loc[m["ventes"].idxmax()]
ui.kpi_strip([
    ui.kpi_html("Gross sales", ui.dh(k["ca"]), list(m["ventes"]), change("ventes"), vs,
                f"Best month: {ui.month_label(best['mois'])}"),
    ui.kpi_html("Sales lines", ui.num(k["commandes"]), list(m["commandes"]), change("commandes"), vs,
                "One line = one product sold"),
    ui.kpi_html("Average sale", ui.dh(k["panier_moyen"]), list(m["moyen"]), change("moyen"), vs,
                "Gross sales ÷ sales lines"),
    ui.kpi_html("Credit sales (carnet)", ui.dh(k["ventes_carnet"]), list(m["carnet"]), change("carnet"), vs,
                f"{k['ventes_carnet'] / k['ca'] * 100:.1f}% of sales", neutral=True),
])

with st.container(border=True):
    ui.card("Revenue per month", "Shaded: Ramadan 2026 (19 Feb – 19 Mar)")
    m["label"] = m["mois"].map(ui.month_label)
    fig = go.Figure(go.Scatter(
        x=m["mois"] + "-15", y=m["ventes"], mode="lines+markers",
        line=dict(color=ui.SERIES, width=2.5),
        marker=dict(size=8, color=ui.SERIES, line=dict(color=ui.SURFACE, width=2)),
        customdata=m[["label", "commandes"]],
        hovertemplate="<b>%{customdata[0]}</b><br>%{y:,.0f} DH<br>%{customdata[1]} sales lines<extra></extra>"))
    fig.add_vrect(x0=RAMADAN_2026[0], x1=RAMADAN_2026[1], fillcolor=ui.ACCENT, opacity=0.08, line_width=0,
                  annotation_text="Ramadan", annotation_position="top left",
                  annotation_font=dict(color=ui.ACCENT, size=12))
    fig = ui.style(fig, height=320)
    fig.update_xaxes(tickformat="%b", tickangle=0, showgrid=False, range=["2026-01-01", "2026-11-30"])
    fig.update_yaxes(ticksuffix=" DH", tickformat=",.0f", rangemode="tozero")
    st.plotly_chart(fig, width="stretch", config=ui.CHART_CONFIG)

left, right = st.columns(2)
with left.container(border=True):
    v = q.ventes_par_ville(DB, **f)
    ui.card("Revenue per city", "Hover for the number of named clients")
    st.plotly_chart(ui.vbar(v["ville"], v["ventes"],
                            "<b>%{x}</b><br>%{y:,.0f} DH<br>%{customdata} named clients<extra></extra>",
                            customdata=v["clients"]),
                    width="stretch", config=ui.CHART_CONFIG)
with right.container(border=True):
    d = q.ventes_par_jour(DB, **f)
    best_day = d.loc[d["ventes"].idxmax(), "jour_nom"]
    ui.card("Revenue by weekday", f"Best day: {best_day} (highlighted)")
    st.plotly_chart(ui.vbar(d["jour_nom"].str[:3], d["ventes"], "<b>%{customdata}</b><br>%{y:,.0f} DH<extra></extra>",
                            colors=[ui.SERIES if j == best_day else ui.SERIES_MUTED for j in d["jour_nom"]],
                            customdata=d["jour_nom"]),
                    width="stretch", config=ui.CHART_CONFIG)
