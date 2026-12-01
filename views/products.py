"""Products page: which products bring the money."""

import streamlit as st

import queries as q
import ui

DB = st.session_state["db"]
f = ui.filters()
ui.page_header("Products", "Which products bring the money", ui.filter_chips(f))

p = q.top_produits(DB, **f, n=100)
if p.empty:
    st.info("No sales for this filter", icon=":material/filter_alt_off:")
    st.stop()

total = p["ventes"].sum()
top = p.iloc[0]
top3 = p.head(3)["ventes"].sum() / total * 100
ui.kpi_strip([
    ui.kpi_html("Top product", top["produit"], note=f"{ui.dh(top['ventes'])} · {top['ventes'] / total * 100:.1f}% of sales"),
    ui.kpi_html("Top 3 share", f"{top3:.1f}%", note="of gross sales"),
    ui.kpi_html("Products sold", ui.num(len(p)), note="out of 25 in the catalog"),
])

left, right = st.columns([3, 2])
with left.container(border=True):
    ui.card("Top 10 products", "Revenue per product")
    st.plotly_chart(ui.hbar(p.head(10), "ventes", "produit", "<b>%{y}</b><br>%{x:,.0f} DH<extra></extra>"),
                    width="stretch", config=ui.CHART_CONFIG)
with right.container(border=True):
    ui.card("All products", "Sorted by revenue")
    t = p.assign(share=p["ventes"] / total * 100)
    st.dataframe(
        t, hide_index=True, width="stretch", height=380,
        column_config={
            "produit": st.column_config.TextColumn("Product"),
            "ventes": st.column_config.NumberColumn("Revenue (DH)", format="%.0f"),
            "quantite": st.column_config.NumberColumn("Units", format="%d"),
            "share": st.column_config.ProgressColumn("Share", format="%.1f%%", min_value=0,
                                                     max_value=float(t["share"].max())),
        })
