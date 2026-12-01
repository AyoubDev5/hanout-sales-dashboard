"""Clients page: best clients and who buys on credit (carnet)."""

import streamlit as st

import queries as q
import ui

DB = st.session_state["db"]
f = ui.filters()
ui.page_header("Clients", "Who buys the most, and who buys on credit", ui.filter_chips(f))

k = q.kpis(DB, **f)
if k["commandes"] == 0:
    st.info("No sales for this filter", icon=":material/filter_alt_off:")
    st.stop()

c = q.top_clients(DB, **f, n=10)
cr = q.credit_par_client(DB, **f, n=10)
v = q.ventes_par_ville(DB, **f)
named = int(v["clients"].sum())
top10 = c["ventes"].sum() / k["ca"] * 100
ui.kpi_strip([
    ui.kpi_html("Named clients", ui.num(named), note="Unnamed sales grouped as 'unknown'"),
    ui.kpi_html("Top 10 share", f"{top10:.1f}%", note="of gross sales"),
    ui.kpi_html("Credit sales (carnet)", ui.dh(k["ventes_carnet"]),
                note=f"{k['ventes_carnet'] / k['ca'] * 100:.1f}% of sales · no repayment data"),
])

left, right = st.columns(2)
with left.container(border=True):
    ui.card("Top 10 clients", "Revenue per client")
    st.plotly_chart(ui.hbar(c, "ventes", "client", "<b>%{y}</b><br>%{x:,.0f} DH<extra></extra>"),
                    width="stretch", config=ui.CHART_CONFIG)
with right.container(border=True):
    ui.card("Top 10 on credit", "Sales on the carnet per client")
    if cr.empty:
        st.caption("No credit sales for this filter.")
    else:
        st.plotly_chart(ui.hbar(cr, "ventes_carnet", "client",
                                "<b>%{y}</b><br>%{x:,.0f} DH on credit<extra></extra>", color="#4a86dc"),
                        width="stretch", config=ui.CHART_CONFIG)
