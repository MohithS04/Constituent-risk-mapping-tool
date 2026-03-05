"""
Scenario Explorer Page
Browse risk scenarios by category, view impact analysis and weight comparisons.
"""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from risk_engine import match_risk_scenarios

CATEGORY_COLORS = {
    "Engagement Risk": "#ff6b81",
    "Compliance Risk": "#feca57",
    "Giving Risk": "#ff9f43",
    "Communication Risk": "#54a0ff",
    "Stewardship Risk": "#a78bfa",
}

CHART_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Inter, sans-serif", color="#FAFAFA"),
    margin=dict(l=40, r=40, t=50, b=40),
)


def render(load_constituents, load_scenarios):
    df = load_constituents()
    scenarios_df = load_scenarios()
    scenarios_list = scenarios_df.to_dict("records")

    # --- Page Header ---
    st.markdown(
        '<div class="page-header">'
        "<h2>⚡ Risk Scenario Explorer</h2>"
        "<p>Browse all 45 risk scenarios, analyze impact, and compare category weights</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    # --- Category Overview KPIs ---
    categories = scenarios_df["category"].unique()
    cols = st.columns(len(categories))
    for col, cat in zip(cols, sorted(categories)):
        cat_scenarios = scenarios_df[scenarios_df["category"] == cat]
        avg_weight = cat_scenarios["weight"].mean()
        color = CATEGORY_COLORS.get(cat, "#54a0ff")
        icon = {"Engagement Risk": "🤝", "Compliance Risk": "📋", "Giving Risk": "💰", 
                "Communication Risk": "📧", "Stewardship Risk": "🎗️"}.get(cat, "📊")
        col.markdown(
            f'<div class="kpi-card">'
            f'<div class="kpi-label">{icon} {cat.replace(" Risk", "")}</div>'
            f'<div class="kpi-value" style="color: {color};">{len(cat_scenarios)}</div>'
            f'<div class="kpi-delta" style="color: #8b8fa3;">Weight: {avg_weight:.0f}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )

    st.markdown("")

    # --- Charts Row ---
    col1, col2 = st.columns(2)

    with col1:
        st.markdown('<div class="section-header">Category Weight Comparison</div>', unsafe_allow_html=True)
        cat_weights = scenarios_df.groupby("category")["weight"].mean().reset_index()
        cat_weights = cat_weights.sort_values("weight", ascending=True)
        
        fig_bar = go.Figure()
        fig_bar.add_trace(
            go.Bar(
                x=cat_weights["weight"],
                y=cat_weights["category"].str.replace(" Risk", ""),
                orientation="h",
                marker=dict(
                    color=[CATEGORY_COLORS.get(c, "#54a0ff") for c in cat_weights["category"]],
                    cornerradius=8,
                ),
                text=cat_weights["weight"].round(1),
                textposition="outside",
                textfont=dict(color="#FAFAFA", size=12),
                hovertemplate="<b>%{y}</b><br>Avg Weight: %{x:.1f}<extra></extra>",
            )
        )
        fig_bar.update_layout(
            **CHART_LAYOUT,
            height=320,
            xaxis=dict(title="Average Weight", gridcolor="rgba(255,255,255,0.05)", range=[0, 12]),
            yaxis=dict(gridcolor="rgba(255,255,255,0.05)"),
            showlegend=False,
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with col2:
        st.markdown('<div class="section-header">Scenarios per Category</div>', unsafe_allow_html=True)
        cat_counts = scenarios_df["category"].value_counts().reset_index()
        cat_counts.columns = ["category", "count"]
        
        fig_pie = go.Figure(
            data=[
                go.Pie(
                    labels=cat_counts["category"].str.replace(" Risk", ""),
                    values=cat_counts["count"],
                    marker=dict(colors=[CATEGORY_COLORS.get(c, "#54a0ff") for c in cat_counts["category"]]),
                    hole=0.5,
                    textinfo="label+value",
                    textfont=dict(size=12),
                    hovertemplate="<b>%{label}</b><br>Scenarios: %{value}<extra></extra>",
                )
            ]
        )
        fig_pie.update_layout(
            **CHART_LAYOUT,
            height=320,
            showlegend=False,
            annotations=[dict(text="<b>45</b><br><span style='font-size:11px;color:#8b8fa3'>Total</span>",
                             x=0.5, y=0.5, font_size=22, showarrow=False, font_color="#FAFAFA")],
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    # --- Impact Analysis ---
    st.markdown('<div class="section-header">📊 Scenario Impact Analysis</div>', unsafe_allow_html=True)
    st.markdown("*How many constituents does each scenario affect?*")

    # Calculate impact for each scenario
    impact_data = []
    for _, scenario in scenarios_df.iterrows():
        count = 0
        for _, constituent in df.iterrows():
            matched = match_risk_scenarios(constituent.to_dict(), [scenario.to_dict()])
            if matched:
                count += 1
        impact_data.append({
            "scenario_name": scenario["scenario_name"],
            "category": scenario["category"],
            "weight": scenario["weight"],
            "affected_count": count,
            "affected_pct": round(count / len(df) * 100, 1),
        })
    
    impact_df = pd.DataFrame(impact_data).sort_values("affected_count", ascending=False)

    # Top impact chart
    top_impact = impact_df.head(15)
    fig_impact = go.Figure()
    fig_impact.add_trace(
        go.Bar(
            x=top_impact["affected_count"],
            y=top_impact["scenario_name"],
            orientation="h",
            marker=dict(
                color=[CATEGORY_COLORS.get(c, "#54a0ff") for c in top_impact["category"]],
                cornerradius=6,
            ),
            text=[f"{c} ({p}%)" for c, p in zip(top_impact["affected_count"], top_impact["affected_pct"])],
            textposition="outside",
            textfont=dict(color="#FAFAFA", size=10),
            hovertemplate="<b>%{y}</b><br>Affected: %{x} constituents<extra></extra>",
        )
    )
    fig_impact.update_layout(
        **CHART_LAYOUT,
        height=500,
        title=dict(text="Top 15 Scenarios by Impact", font=dict(size=14)),
        xaxis=dict(title="Constituents Affected", gridcolor="rgba(255,255,255,0.05)"),
        yaxis=dict(autorange="reversed", gridcolor="rgba(255,255,255,0.05)"),
        showlegend=False,
    )
    st.plotly_chart(fig_impact, use_container_width=True)

    # --- Scenario Browser ---
    st.markdown('<div class="section-header">📋 All Risk Scenarios</div>', unsafe_allow_html=True)
    
    selected_cat = st.selectbox("Filter by Category", ["All"] + sorted(scenarios_df["category"].unique().tolist()))
    
    if selected_cat != "All":
        browse_df = impact_df[impact_df["category"] == selected_cat].copy()
    else:
        browse_df = impact_df.copy()
    
    for _, row in browse_df.iterrows():
        cat_color = CATEGORY_COLORS.get(row["category"], "#54a0ff")
        pct = row["affected_pct"]
        bar_color = "#ff4757" if pct > 50 else "#ff9f43" if pct > 25 else "#54a0ff" if pct > 10 else "#2ed573"
        
        st.markdown(
            f'<div style="background: linear-gradient(135deg, rgba(26,29,41,0.9), rgba(37,40,54,0.9)); '
            f'border: 1px solid rgba(108,99,255,0.1); border-left: 4px solid {cat_color}; '
            f'padding: 12px 16px; margin-bottom: 8px; border-radius: 0 12px 12px 0;">'
            f'<div style="display: flex; justify-content: space-between; align-items: center;">'
            f'<div>'
            f'<span style="color: #FAFAFA; font-weight: 600; font-size: 0.9rem;">{row["scenario_name"]}</span><br>'
            f'<span style="color: {cat_color}; font-size: 0.75rem; font-weight: 500;">{row["category"]} · Weight: {row["weight"]}</span>'
            f'</div>'
            f'<div style="text-align: right;">'
            f'<span style="color: {bar_color}; font-weight: 700; font-size: 1.1rem;">{row["affected_count"]}</span>'
            f'<span style="color: #8b8fa3; font-size: 0.75rem;"> ({pct}%)</span>'
            f'</div></div></div>',
            unsafe_allow_html=True,
        )
