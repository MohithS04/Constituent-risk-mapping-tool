"""
Meeting Prep Page
Auto-generated meeting prep report with filters, downloadable CSV and PDF.
"""

import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import sys
import os
import io
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from risk_engine import match_risk_scenarios, get_risk_summary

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


def generate_pdf_report(report_df, scenarios_df, title, filters_text):
    """Generate a PDF meeting prep report."""
    from fpdf import FPDF

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    
    # Title
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 12, title, ln=True, align="C")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 8, f"Generated: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}", ln=True, align="C")
    pdf.cell(0, 6, f"Filters: {filters_text}", ln=True, align="C")
    pdf.ln(8)
    
    # Summary stats
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, "Executive Summary", ln=True)
    pdf.set_font("Helvetica", "", 10)
    
    total = len(report_df)
    critical = len(report_df[report_df["risk_tier"] == "Critical"])
    high = len(report_df[report_df["risk_tier"] == "High"])
    avg_score = report_df["risk_score"].mean() if total > 0 else 0
    
    pdf.cell(0, 6, f"Total Constituents in Report: {total}", ln=True)
    pdf.cell(0, 6, f"Critical Risk: {critical}  |  High Risk: {high}  |  Avg Risk Score: {avg_score:.1f}", ln=True)
    pdf.ln(6)
    
    # Constituent list
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, "High-Priority Constituents", ln=True)
    
    # Table header
    pdf.set_font("Helvetica", "B", 8)
    col_widths = [12, 40, 35, 20, 15, 25, 22]
    headers = ["ID", "Name", "Department", "Score", "Tier", "Total Giving", "Days Contact"]
    for w, h in zip(col_widths, headers):
        pdf.cell(w, 7, h, border=1, align="C")
    pdf.ln()
    
    # Table rows
    pdf.set_font("Helvetica", "", 7)
    for _, row in report_df.head(50).iterrows():
        pdf.cell(col_widths[0], 6, str(int(row["id"])), border=1, align="C")
        pdf.cell(col_widths[1], 6, str(row["name"])[:25], border=1)
        pdf.cell(col_widths[2], 6, str(row["department"])[:22], border=1)
        pdf.cell(col_widths[3], 6, f'{row["risk_score"]:.1f}', border=1, align="C")
        pdf.cell(col_widths[4], 6, str(row["risk_tier"]), border=1, align="C")
        pdf.cell(col_widths[5], 6, f'${row["total_giving"]:,.0f}', border=1, align="R")
        pdf.cell(col_widths[6], 6, str(int(row["last_contact_days"])), border=1, align="C")
        pdf.ln()
    
    # Action items
    pdf.ln(8)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, "Recommended Action Items", ln=True)
    pdf.set_font("Helvetica", "", 9)
    
    actions = []
    if critical > 0:
        actions.append(f"1. URGENT: Review {critical} critical-risk constituent(s) immediately")
    if high > 0:
        actions.append(f"2. Schedule outreach for {high} high-risk constituent(s) within 2 weeks")
    
    compliance_count = report_df["compliance_flag"].sum()
    if compliance_count > 0:
        actions.append(f"3. Resolve {int(compliance_count)} compliance issue(s) - data quality flags")
    
    long_no_contact = len(report_df[report_df["last_contact_days"] >= 365])
    if long_no_contact > 0:
        actions.append(f"4. Re-engage {long_no_contact} constituent(s) with 365+ days since last contact")
    
    actions.append(f"5. Update engagement records for all constituents post-meeting")
    
    for action in actions:
        pdf.cell(0, 7, action, ln=True)
    
    return pdf.output()


def render(load_constituents, load_scenarios, get_db_connection):
    df = load_constituents()
    scenarios_df = load_scenarios()

    # --- Page Header ---
    st.markdown(
        '<div class="page-header">'
        "<h2>📋 Meeting Prep Report</h2>"
        "<p>Auto-generated quarterly review meeting preparation with downloadable reports</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    # --- Filters ---
    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        dept_filter = st.multiselect("Filter by Department", options=sorted(df["department"].unique()), default=[], key="mp_dept")
    with col_f2:
        tier_filter = st.multiselect("Filter by Risk Tier", options=["Critical", "High", "Medium", "Low"], 
                                      default=["Critical", "High"], key="mp_tier")
    with col_f3:
        sort_by = st.selectbox("Sort By", ["Risk Score (High → Low)", "Last Contact (Oldest First)", 
                                            "Total Giving (High → Low)", "Name (A-Z)"])

    # Apply filters
    report_df = df.copy()
    if dept_filter:
        report_df = report_df[report_df["department"].isin(dept_filter)]
    if tier_filter:
        report_df = report_df[report_df["risk_tier"].isin(tier_filter)]

    # Sort
    if sort_by == "Risk Score (High → Low)":
        report_df = report_df.sort_values("risk_score", ascending=False)
    elif sort_by == "Last Contact (Oldest First)":
        report_df = report_df.sort_values("last_contact_days", ascending=False)
    elif sort_by == "Total Giving (High → Low)":
        report_df = report_df.sort_values("total_giving", ascending=False)
    else:
        report_df = report_df.sort_values("name")

    filters_text = f"Departments: {', '.join(dept_filter) if dept_filter else 'All'} | Tiers: {', '.join(tier_filter) if tier_filter else 'All'}"

    # --- Report Summary ---
    st.markdown('<div class="section-header">📊 Report Overview</div>', unsafe_allow_html=True)
    
    cols = st.columns(4)
    total = len(report_df)
    critical = len(report_df[report_df["risk_tier"] == "Critical"])
    high = len(report_df[report_df["risk_tier"] == "High"])
    avg_score = report_df["risk_score"].mean() if total > 0 else 0
    
    kpis = [
        ("In Report", str(total), "#6C63FF"),
        ("Critical", str(critical), "#ff4757"),
        ("High Risk", str(high), "#ff9f43"),
        ("Avg Score", f"{avg_score:.1f}", "#54a0ff"),
    ]
    for col, (label, value, color) in zip(cols, kpis):
        col.markdown(
            f'<div class="kpi-card">'
            f'<div class="kpi-label">{label}</div>'
            f'<div class="kpi-value" style="color: {color};">{value}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )

    st.markdown("")

    # --- Downloadable Reports ---
    col_dl1, col_dl2, col_dl3 = st.columns([1, 1, 2])
    
    with col_dl1:
        # CSV download
        csv = report_df.to_csv(index=False)
        st.download_button(
            "📥 Download CSV",
            data=csv,
            file_name=f"meeting_prep_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True,
        )

    with col_dl2:
        # PDF download
        pdf_bytes = bytes(generate_pdf_report(report_df, scenarios_df, "Quarterly Review Meeting Prep", filters_text))
        st.download_button(
            "📄 Download PDF",
            data=pdf_bytes,
            file_name=f"meeting_prep_{datetime.now().strftime('%Y%m%d')}.pdf",
            mime="application/pdf",
            use_container_width=True,
        )

    # --- Department Breakdown Chart ---
    st.markdown('<div class="section-header">🏢 Department Breakdown</div>', unsafe_allow_html=True)
    
    if total > 0:
        dept_breakdown = report_df.groupby(["department", "risk_tier"]).size().reset_index(name="count")
        
        fig_dept = go.Figure()
        for tier in ["Critical", "High", "Medium", "Low"]:
            tier_data = dept_breakdown[dept_breakdown["risk_tier"] == tier]
            if not tier_data.empty:
                fig_dept.add_trace(
                    go.Bar(
                        x=tier_data["department"],
                        y=tier_data["count"],
                        name=tier,
                        marker_color=TIER_COLORS[tier],
                        text=tier_data["count"],
                        textposition="inside",
                        hovertemplate="<b>%{x}</b><br>%{data.name}: %{y}<extra></extra>",
                    )
                )
        fig_dept.update_layout(
            **CHART_LAYOUT,
            height=350,
            barmode="stack",
            xaxis=dict(gridcolor="rgba(255,255,255,0.05)"),
            yaxis=dict(title="Count", gridcolor="rgba(255,255,255,0.05)"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(fig_dept, use_container_width=True)

    # --- Action Items ---
    st.markdown('<div class="section-header">🎯 Recommended Action Items</div>', unsafe_allow_html=True)

    if total > 0:
        actions = []
        if critical > 0:
            actions.append(("🔴", "URGENT", f"Review {critical} critical-risk constituent(s) immediately — schedule priority meetings"))
        if high > 0:
            actions.append(("🟠", "HIGH PRIORITY", f"Schedule outreach for {high} high-risk constituent(s) within 2 weeks"))
        
        compliance_count = int(report_df["compliance_flag"].sum())
        if compliance_count > 0:
            actions.append(("🟡", "COMPLIANCE", f"Resolve {compliance_count} compliance issue(s) — verify and update data records"))
        
        long_no_contact = len(report_df[report_df["last_contact_days"] >= 365])
        if long_no_contact > 0:
            actions.append(("🔵", "RE-ENGAGE", f"Initiate re-engagement for {long_no_contact} constituent(s) with 365+ days since last contact"))
        
        lapsed_giving = len(report_df[(report_df["total_giving"] >= 1000) & (report_df["last_contact_days"] >= 365)])
        if lapsed_giving > 0:
            actions.append(("🟣", "LAPSED DONORS", f"Develop retention strategy for {lapsed_giving} lapsed donor(s) with significant giving history"))
        
        actions.append(("⚪", "POST-MEETING", "Update all constituent engagement records after the quarterly review"))

        for icon, priority, text in actions:
            color = {"URGENT": "#ff4757", "HIGH PRIORITY": "#ff9f43", "COMPLIANCE": "#feca57", 
                     "RE-ENGAGE": "#54a0ff", "LAPSED DONORS": "#a78bfa", "POST-MEETING": "#8b8fa3"}.get(priority, "#8b8fa3")
            st.markdown(
                f'<div style="background: rgba(26,29,41,0.8); border-left: 4px solid {color}; '
                f'padding: 10px 16px; margin-bottom: 8px; border-radius: 0 10px 10px 0;">'
                f'<span style="color: {color}; font-weight: 700; font-size: 0.75rem;">{icon} {priority}</span><br>'
                f'<span style="color: #FAFAFA; font-size: 0.9rem;">{text}</span>'
                f"</div>",
                unsafe_allow_html=True,
            )
    else:
        st.info("No constituents match the current filters.")

    # --- Constituent Table ---
    st.markdown('<div class="section-header">📝 Full Constituent List</div>', unsafe_allow_html=True)
    
    if total > 0:
        display_df = report_df[["id", "name", "department", "risk_score", "risk_tier", "engagement_score", 
                                 "last_contact_days", "gift_count", "total_giving", "last_gift_date", "compliance_flag"]].copy()
        display_df["compliance_flag"] = display_df["compliance_flag"].map({1: "⚠️ Yes", 0: "✅ No"})
        display_df["total_giving"] = display_df["total_giving"].apply(lambda x: f"${x:,.2f}")
        display_df.columns = ["ID", "Name", "Department", "Risk Score", "Tier", "Engagement", 
                              "Days Contact", "Gifts", "Total Giving", "Last Gift", "Compliance"]
        
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            height=500,
            column_config={
                "Risk Score": st.column_config.ProgressColumn("Risk Score", min_value=0, max_value=100, format="%.1f"),
                "Engagement": st.column_config.ProgressColumn("Engagement", min_value=0, max_value=100, format="%d"),
            },
        )
