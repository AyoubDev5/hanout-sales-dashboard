"""Data cleaning page: what happened to the raw CSV."""

import plotly.graph_objects as go
import streamlit as st

import queries as q
import ui

DB = st.session_state["db"]
ui.page_header("Data cleaning", "What happened to the raw CSV before the analysis",
               ["Whole file", "Filters don't apply"])

rep = q.cleaning_report(DB)
removed = int(rep.loc[rep["type"] == "removed", "lignes"].sum())
moved = int(rep.loc[rep["type"] == "moved", "lignes"].sum())
fixed = int(rep.loc[rep["type"] == "fixed", "lignes"].sum())
ui.kpi_strip([
    ui.kpi_html("Rows removed", ui.num(removed), note="Duplicates, test rows, bad quantities"),
    ui.kpi_html("Rows moved to returns", ui.num(moved), note="Negative quantities"),
    ui.kpi_html("Values fixed", ui.num(fixed), note="Dates, spellings, prices, names"),
])

shown = rep[rep["lignes"] > 0].sort_values("lignes")
with st.container(border=True):
    ui.card("Rows touched per cleaning step", "Color = what happened to the row")
    fig = go.Figure()
    for kind, color in ui.TYPE_COLORS.items():
        part = shown[shown["type"] == kind]
        fig.add_bar(x=part["lignes"], y=part["etape"], orientation="h", name=kind,
                    marker=dict(color=color, cornerradius=4), text=part["lignes"], textposition="outside",
                    cliponaxis=False, textfont=dict(color=ui.INK_2, family="Fira Code"),
                    customdata=part["decision"],
                    hovertemplate="<b>%{y}</b> · " + kind + "<br>%{x} rows<br>%{customdata}<extra></extra>")
    fig = ui.style(fig, height=380)
    fig.update_layout(showlegend=True, legend=dict(orientation="h", y=1.08, x=0, font=dict(color=ui.INK_2)),
                      margin=dict(l=8, r=60, t=30, b=8), barmode="overlay")
    fig.update_xaxes(showgrid=False, showticklabels=False)
    fig.update_yaxes(showgrid=False, categoryorder="array", categoryarray=list(shown["etape"]))
    st.plotly_chart(fig, width="stretch", config=ui.CHART_CONFIG)

with st.expander("Table view"):
    st.dataframe(rep.rename(columns={"etape": "step", "lignes": "rows"}), hide_index=True, width="stretch")
