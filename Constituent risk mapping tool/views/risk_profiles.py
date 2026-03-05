"""
Risk Profiles Page
Searchable/filterable constituent list with detailed risk breakdowns.
"""

import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from risk_engine import match_risk_scenarios, get_risk_summary

TIER_COLORS = {
    "Critical": "#ff4757",
    "High": "#ff9f43",
    "Medium": "#54a0ff",
    "Low": "#2ed573",
}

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


def render(load_constituents, load_scenarios, get_db_connection):
    df = load_constituents()
    scenarios_df = load_scenarios()

    # --- Page Header ---
    st.markdown(
        '<div class="page-header">'
        "<h2>👤 Constituent Risk Profiles</h2>"
        "<p>Search, filter, and explore individual risk profiles with detailed breakdowns</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    # --- Filters ---
    col_f1, col_f2, col_f3, col_f4 = st.columns(4)
    with col_f1:
        search = st.text_input("🔍 Search by Name", placeholder="Type a name...")
    with col_f2:
        dept_filter = st.multiselect("Department", options=sorted(df["department"].unique()), default=[])
    with col_f3:
        tier_filter = st.multiselect("Risk Tier", options=["Critical", "High", "Medium", "Low"], default=[])
    with col_f4:
        year_range = st.slider("Grad Year Range", int(df["grad_year"].min()), int(df["grad_year"].max()),
                                (int(df["grad_year"].min()), int(df["grad_year"].max())))

    # Apply filters
    filtered = df.copy()
    if search:
        filtered = filtered[filtered["name"].str.contains(search, case=False, na=False)]
    if dept_filter:
        filtered = filtered[filtered["department"].isin(dept_filter)]
    if tier_filter:
        filtered = filtered[filtered["risk_tier"].isin(tier_filter)]
    filtered = filtered[(filtered["grad_year"] >= year_range[0]) & (filtered["grad_year"] <= year_range[1])]

    st.markdown(f"**Showing {len(filtered)} of {len(df)} constituents**")

    # --- Constituent Table ---
    display_df = filtered[["id", "name", "department", "email", "grad_year", "risk_score", "risk_tier", "engagement_score", "last_contact_days", "total_giving"]].copy()
    display_df["total_giving"] = display_df["total_giving"].apply(lambda x: f"${x:,.2f}")
    display_df.columns = ["ID", "Name", "Department", "Email", "Grad Year", "Risk Score", "Tier", "Engagement", "Days Contact", "Total Giving"]

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        height=400,
        column_config={
            "Risk Score": st.column_config.ProgressColumn("Risk Score", min_value=0, max_value=100, format="%.1f"),
            "Engagement": st.column_config.ProgressColumn("Engagement", min_value=0, max_value=100, format="%d"),
        },
    )

    st.markdown("---")

    # --- Constituent Detail ---
    st.markdown('<div class="section-header">🔎 Constituent Detail View</div>', unsafe_allow_html=True)
    
    constituent_names = filtered[["id", "name"]].apply(lambda row: f"{row['id']} - {row['name']}", axis=1).tolist()
    if not constituent_names:
        st.info("No constituents match the current filters.")
        return
        
    selected = st.selectbox("Select Constituent", options=constituent_names)
    selected_id = int(selected.split(" - ")[0])
    
    row = df[df["id"] == selected_id].iloc[0]
    constituent_dict = row.to_dict()

    # Convert scenarios to list of dicts
    scenarios_list = scenarios_df.to_dict("records")
    summary = get_risk_summary(constituent_dict, scenarios_list)

    # --- Detail Layout ---
    col_d1, col_d2, col_d3 = st.columns([1.2, 1.2, 1.6])

    with col_d1:
        tier_color = TIER_COLORS.get(summary["risk_tier"], "#54a0ff")
        st.markdown(
            f'<div class="kpi-card">'
            f'<div class="kpi-label">Risk Score</div>'
            f'<div class="kpi-value" style="color: {tier_color};">{summary["risk_score"]}</div>'
            f'<div class="kpi-delta"><span class="tier-{summary["risk_tier"].lower()}">{summary["risk_tier"]}</span></div>'
            f"</div>",
            unsafe_allow_html=True,
        )
        st.markdown("")
        info_items = [
            ("📧 Email", row["email"]),
            ("🏢 Department", row["department"]),
            ("🎓 Grad Year", row["grad_year"]),
            ("📞 Last Contact", f'{row["last_contact_days"]} days ago'),
            ("🎁 Gifts", f'{row["gift_count"]} gifts (${row["total_giving"]:,.2f})'),
            ("📅 Last Gift", row["last_gift_date"] or "Never"),
            ("⚠️ Compliance", "Flagged" if row["compliance_flag"] else "Clear"),
        ]
        for label, value in info_items:
            st.markdown(f"**{label}:** {value}")

    with col_d2:
        # Radar chart with risk categories
        categories = ["Engagement", "Compliance", "Giving", "Communication", "Stewardship"]
        cat_map = {
            "Engagement Risk": "Engagement",
            "Compliance Risk": "Compliance",
            "Giving Risk": "Giving",
            "Communication Risk": "Communication",
            "Stewardship Risk": "Stewardship",
        }
        
        # Calculate category scores based on matched scenarios
        cat_scores = {c: 0 for c in categories}
        for s in summary["matched_scenarios"]:
            cat = cat_map.get(s["category"], "")
            if cat:
                cat_scores[cat] += s["weight"]
        
        # Normalize to 0-100 (max possible per category is ~9 scenarios * weight)
        max_weights = {"Engagement": 63, "Compliance": 81, "Giving": 72, "Communication": 54, "Stewardship": 45}
        radar_values = [min(100, cat_scores[c] / max_weights[c] * 100) for c in categories]

        fig_radar = go.Figure()
        fig_radar.add_trace(
            go.Scatterpolar(
                r=radar_values + [radar_values[0]],
                theta=categories + [categories[0]],
                fill="toself",
                fillcolor="rgba(108, 99, 255, 0.15)",
                line=dict(color="#6C63FF", width=2),
                marker=dict(size=6, color="#6C63FF"),
                hovertemplate="%{theta}: %{r:.1f}<extra></extra>",
            )
        )
        fig_radar.update_layout(
            **CHART_LAYOUT,
            height=320,
            polar=dict(
                radialaxis=dict(visible=True, range=[0, 100], gridcolor="rgba(255,255,255,0.1)", tickfont=dict(size=9)),
                angularaxis=dict(gridcolor="rgba(255,255,255,0.1)", tickfont=dict(size=11)),
                bgcolor="rgba(0,0,0,0)",
            ),
            title=dict(text="Risk Category Breakdown", font=dict(size=14)),
        )
        st.plotly_chart(fig_radar, use_container_width=True)

    with col_d3:
        st.markdown(f'**⚡ Matched Risk Scenarios ({summary["matched_count"]})**')
        if summary["matched_scenarios"]:
            for s in summary["matched_scenarios"]:
                cat_color = CATEGORY_COLORS.get(s["category"], "#54a0ff")
                st.markdown(
                    f'<div style="background: rgba(26,29,41,0.8); border-left: 3px solid {cat_color}; '
                    f'padding: 8px 12px; margin-bottom: 6px; border-radius: 0 8px 8px 0;">'
                    f'<span style="color: {cat_color}; font-weight: 600; font-size: 0.75rem;">{s["category"]} (wt: {s["weight"]})</span><br>'
                    f'<span style="color: #FAFAFA; font-size: 0.85rem;">{s["scenario_name"]}</span>'
                    f"</div>",
                    unsafe_allow_html=True,
                )
        else:
            st.success("No risk scenarios matched for this constituent. 🎉")
