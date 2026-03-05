"""
Executive Dashboard Page
High-level KPIs, risk distribution charts, and top-risk constituents.
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd


TIER_COLORS = {
    "Critical": "#ff4757",
    "High": "#ff9f43",
    "Medium": "#54a0ff",
    "Low": "#2ed573",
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

    # --- Page Header ---
    st.markdown(
        '<div class="page-header">'
        "<h2>📊 Executive Dashboard</h2>"
        "<p>Real-time risk overview for quarterly review preparation</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    # --- KPI Cards ---
    total = len(df)
    critical = len(df[df["risk_tier"] == "Critical"])
    high = len(df[df["risk_tier"] == "High"])
    avg_score = df["risk_score"].mean()
    compliance_issues = df["compliance_flag"].sum()
    at_risk = critical + high

    cols = st.columns(5)
    kpi_data = [
        ("Total Constituents", f"{total}", "#6C63FF", f"{len(df[df['risk_tier']=='Low'])} low risk"),
        ("Critical Risk", f"{critical}", "#ff4757", f"{critical/total*100:.1f}% of total"),
        ("High Risk", f"{high}", "#ff9f43", f"{high/total*100:.1f}% of total"),
        ("Avg Risk Score", f"{avg_score:.1f}", "#54a0ff", f"{at_risk} need attention"),
        ("Compliance Issues", f"{int(compliance_issues)}", "#feca57", f"{compliance_issues/total*100:.1f}% flagged"),
    ]

    for col, (label, value, color, delta) in zip(cols, kpi_data):
        col.markdown(
            f'<div class="kpi-card">'
            f'<div class="kpi-label">{label}</div>'
            f'<div class="kpi-value" style="color: {color};">{value}</div>'
            f'<div class="kpi-delta" style="color: #8b8fa3;">{delta}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )

    st.markdown("")

    # --- Charts Row 1 ---
    col1, col2 = st.columns(2)

    with col1:
        st.markdown('<div class="section-header">Risk Tier Distribution</div>', unsafe_allow_html=True)
        tier_counts = df["risk_tier"].value_counts().reindex(["Critical", "High", "Medium", "Low"], fill_value=0)
        fig_donut = go.Figure(
            data=[
                go.Pie(
                    labels=tier_counts.index,
                    values=tier_counts.values,
                    hole=0.55,
                    marker=dict(colors=[TIER_COLORS[t] for t in tier_counts.index]),
                    textinfo="label+value",
                    textfont=dict(size=13, family="Inter"),
                    hovertemplate="<b>%{label}</b><br>Count: %{value}<br>Percentage: %{percent}<extra></extra>",
                )
            ]
        )
        fig_donut.update_layout(
            **CHART_LAYOUT,
            height=380,
            showlegend=True,
            legend=dict(orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5),
            annotations=[
                dict(
                    text=f"<b>{at_risk}</b><br><span style='font-size:11px;color:#8b8fa3'>At Risk</span>",
                    x=0.5, y=0.5, font_size=24, showarrow=False, font_color="#FAFAFA",
                )
            ],
        )
        st.plotly_chart(fig_donut, use_container_width=True)

    with col2:
        st.markdown('<div class="section-header">Risk Score Distribution</div>', unsafe_allow_html=True)
        fig_hist = go.Figure()
        fig_hist.add_trace(
            go.Histogram(
                x=df["risk_score"],
                nbinsx=25,
                marker=dict(
                    color=df["risk_score"],
                    colorscale=[[0, "#2ed573"], [0.33, "#54a0ff"], [0.66, "#ff9f43"], [1, "#ff4757"]],
                    line=dict(width=0.5, color="rgba(255,255,255,0.1)"),
                ),
                hovertemplate="Score range: %{x}<br>Count: %{y}<extra></extra>",
            )
        )
        # Add tier threshold lines
        for threshold, label, color in [(25, "Low/Med", "#54a0ff"), (50, "Med/High", "#ff9f43"), (75, "High/Crit", "#ff4757")]:
            fig_hist.add_vline(x=threshold, line=dict(color=color, width=1.5, dash="dash"))
            fig_hist.add_annotation(x=threshold, y=1, yref="paper", text=label, font=dict(color=color, size=10), showarrow=False, yshift=10)

        fig_hist.update_layout(
            **CHART_LAYOUT,
            height=380,
            xaxis=dict(title="Risk Score", gridcolor="rgba(255,255,255,0.05)", range=[0, 100]),
            yaxis=dict(title="Count", gridcolor="rgba(255,255,255,0.05)"),
            showlegend=False,
            bargap=0.05,
        )
        st.plotly_chart(fig_hist, use_container_width=True)

    # --- Charts Row 2 ---
    col3, col4 = st.columns(2)

    with col3:
        st.markdown('<div class="section-header">Department Risk Heatmap</div>', unsafe_allow_html=True)
        dept_tier = df.groupby(["department", "risk_tier"]).size().unstack(fill_value=0)
        # Reorder columns
        for t in ["Critical", "High", "Medium", "Low"]:
            if t not in dept_tier.columns:
                dept_tier[t] = 0
        dept_tier = dept_tier[["Critical", "High", "Medium", "Low"]]
        
        fig_heat = go.Figure(
            data=go.Heatmap(
                z=dept_tier.values,
                x=dept_tier.columns,
                y=dept_tier.index,
                colorscale=[[0, "#1a1d29"], [0.25, "#2346a0"], [0.5, "#54a0ff"], [0.75, "#ff9f43"], [1, "#ff4757"]],
                text=dept_tier.values,
                texttemplate="%{text}",
                textfont=dict(size=14, color="white"),
                hovertemplate="Dept: %{y}<br>Tier: %{x}<br>Count: %{z}<extra></extra>",
            )
        )
        fig_heat.update_layout(
            **CHART_LAYOUT,
            height=350,
            xaxis=dict(side="top"),
            yaxis=dict(autorange="reversed"),
        )
        st.plotly_chart(fig_heat, use_container_width=True)

    with col4:
        st.markdown('<div class="section-header">Risk by Graduation Decade</div>', unsafe_allow_html=True)
        df_dec = df.copy()
        df_dec["decade"] = (df_dec["grad_year"] // 10) * 10
        decade_stats = df_dec.groupby("decade").agg(
            avg_score=("risk_score", "mean"),
            count=("id", "count"),
        ).reset_index()
        decade_stats["decade_label"] = decade_stats["decade"].astype(str) + "s"

        fig_decade = go.Figure()
        fig_decade.add_trace(
            go.Bar(
                x=decade_stats["decade_label"],
                y=decade_stats["avg_score"],
                marker=dict(
                    color=decade_stats["avg_score"],
                    colorscale=[[0, "#2ed573"], [0.5, "#54a0ff"], [1, "#ff4757"]],
                    line=dict(width=0),
                    cornerradius=6,
                ),
                text=decade_stats["avg_score"].round(1),
                textposition="outside",
                textfont=dict(color="#FAFAFA", size=11),
                hovertemplate="<b>%{x}</b><br>Avg Risk: %{y:.1f}<br>Count: %{customdata}<extra></extra>",
                customdata=decade_stats["count"],
            )
        )
        fig_decade.update_layout(
            **CHART_LAYOUT,
            height=350,
            xaxis=dict(title="Graduation Decade", gridcolor="rgba(255,255,255,0.05)"),
            yaxis=dict(title="Avg Risk Score", gridcolor="rgba(255,255,255,0.05)", range=[0, 100]),
            showlegend=False,
        )
        st.plotly_chart(fig_decade, use_container_width=True)

    # --- Top 10 High-Risk Constituents ---
    st.markdown('<div class="section-header">🔴 Top 10 Highest-Risk Constituents</div>', unsafe_allow_html=True)
    
    top10 = df.head(10)[["id", "name", "department", "risk_score", "risk_tier", "engagement_score", "last_contact_days", "total_giving", "compliance_flag"]].copy()
    top10["compliance_flag"] = top10["compliance_flag"].map({1: "⚠️ Yes", 0: "✅ No"})
    top10["total_giving"] = top10["total_giving"].apply(lambda x: f"${x:,.2f}")
    top10.columns = ["ID", "Name", "Department", "Risk Score", "Risk Tier", "Engagement", "Days Since Contact", "Total Giving", "Compliance Issue"]
    
    st.dataframe(
        top10,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Risk Score": st.column_config.ProgressColumn(
                "Risk Score", min_value=0, max_value=100, format="%.1f",
            ),
            "Engagement": st.column_config.ProgressColumn(
                "Engagement", min_value=0, max_value=100, format="%d",
            ),
        },
    )
