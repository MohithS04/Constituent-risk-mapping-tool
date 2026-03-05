"""
Data Management Page
View/edit constituent records, re-run risk calculations, view DB stats.
"""

import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import sqlite3
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from risk_engine import calculate_risk_score, classify_risk_tier

CHART_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Inter, sans-serif", color="#FAFAFA"),
    margin=dict(l=40, r=40, t=50, b=40),
)


def render(load_constituents, load_scenarios, get_db_connection, db_path):
    df = load_constituents()
    scenarios_df = load_scenarios()

    # --- Page Header ---
    st.markdown(
        '<div class="page-header">'
        "<h2>⚙️ Data Management</h2>"
        "<p>Manage constituent records, recalculate risk scores, and view database statistics</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    # --- Tabs ---
    tab1, tab2, tab3 = st.tabs(["📊 Database Statistics", "✏️ Edit Records", "🔄 Recalculate Risks"])

    # ==================== TAB 1: DATABASE STATISTICS ====================
    with tab1:
        st.markdown('<div class="section-header">Database Overview</div>', unsafe_allow_html=True)
        
        cols = st.columns(4)
        db_size = os.path.getsize(db_path) / 1024  # KB
        kpis = [
            ("Constituents", str(len(df)), "#6C63FF"),
            ("Risk Scenarios", str(len(scenarios_df)), "#a78bfa"),
            ("DB Size", f"{db_size:.1f} KB", "#54a0ff"),
            ("Compliance Flags", str(int(df["compliance_flag"].sum())), "#feca57"),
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

        col1, col2 = st.columns(2)

        with col1:
            st.markdown('<div class="section-header">Department Distribution</div>', unsafe_allow_html=True)
            dept_counts = df["department"].value_counts().reset_index()
            dept_counts.columns = ["department", "count"]
            
            fig_dept = go.Figure(
                data=[
                    go.Bar(
                        x=dept_counts["department"],
                        y=dept_counts["count"],
                        marker=dict(
                            color=["#6C63FF", "#a78bfa", "#54a0ff", "#48dbfb", "#2ed573"],
                            cornerradius=8,
                        ),
                        text=dept_counts["count"],
                        textposition="outside",
                        textfont=dict(color="#FAFAFA"),
                        hovertemplate="<b>%{x}</b><br>Count: %{y}<extra></extra>",
                    )
                ]
            )
            fig_dept.update_layout(
                **CHART_LAYOUT,
                height=300,
                xaxis=dict(gridcolor="rgba(255,255,255,0.05)"),
                yaxis=dict(title="Count", gridcolor="rgba(255,255,255,0.05)"),
                showlegend=False,
            )
            st.plotly_chart(fig_dept, use_container_width=True)

        with col2:
            st.markdown('<div class="section-header">Risk Tier Summary</div>', unsafe_allow_html=True)
            tier_stats = df.groupby("risk_tier").agg(
                count=("id", "count"),
                avg_score=("risk_score", "mean"),
                avg_engagement=("engagement_score", "mean"),
                avg_giving=("total_giving", "mean"),
            ).reindex(["Critical", "High", "Medium", "Low"]).reset_index()

            st.dataframe(
                tier_stats.rename(columns={
                    "risk_tier": "Tier",
                    "count": "Count",
                    "avg_score": "Avg Risk Score",
                    "avg_engagement": "Avg Engagement",
                    "avg_giving": "Avg Giving ($)",
                }),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Avg Risk Score": st.column_config.NumberColumn(format="%.1f"),
                    "Avg Engagement": st.column_config.NumberColumn(format="%.1f"),
                    "Avg Giving ($)": st.column_config.NumberColumn(format="$%.2f"),
                },
            )

        # Field statistics
        st.markdown('<div class="section-header">Field Statistics</div>', unsafe_allow_html=True)
        stats = df[["engagement_score", "last_contact_days", "gift_count", "total_giving", "risk_score"]].describe()
        st.dataframe(stats.round(2), use_container_width=True)

    # ==================== TAB 2: EDIT RECORDS ====================
    with tab2:
        st.markdown('<div class="section-header">Edit Constituent Record</div>', unsafe_allow_html=True)
        
        # Select constituent
        constituent_options = df.apply(lambda row: f"{row['id']} - {row['name']} ({row['risk_tier']})", axis=1).tolist()
        selected = st.selectbox("Select Constituent to Edit", options=constituent_options, key="dm_select")
        selected_id = int(selected.split(" - ")[0])
        
        row = df[df["id"] == selected_id].iloc[0]
        
        st.markdown("---")
        
        col_e1, col_e2, col_e3 = st.columns(3)
        
        with col_e1:
            new_name = st.text_input("Name", value=row["name"])
            new_dept = st.selectbox("Department", options=sorted(df["department"].unique()),
                                     index=sorted(df["department"].unique()).tolist().index(row["department"]))
            new_email = st.text_input("Email", value=row["email"])
        
        with col_e2:
            new_grad_year = st.number_input("Grad Year", min_value=1950, max_value=2025, value=int(row["grad_year"]))
            new_engagement = st.slider("Engagement Score", 0, 100, int(row["engagement_score"]))
            new_contact_days = st.number_input("Last Contact Days", min_value=0, max_value=900, value=int(row["last_contact_days"]))
        
        with col_e3:
            new_gift_count = st.number_input("Gift Count", min_value=0, max_value=100, value=int(row["gift_count"]))
            new_total_giving = st.number_input("Total Giving ($)", min_value=0.0, max_value=500000.0, value=float(row["total_giving"]), step=100.0)
            new_compliance = st.selectbox("Compliance Flag", options=[0, 1], index=int(row["compliance_flag"]))
        
        new_last_gift = st.text_input("Last Gift Date (YYYY-MM-DD or empty)", 
                                       value=row["last_gift_date"] if row["last_gift_date"] else "")
        
        if st.button("💾 Save Changes", use_container_width=True):
            # Recalculate risk score
            updated_data = {
                "engagement_score": new_engagement,
                "last_contact_days": new_contact_days,
                "gift_count": new_gift_count,
                "total_giving": new_total_giving,
                "compliance_flag": new_compliance,
                "last_gift_date": new_last_gift if new_last_gift else None,
            }
            new_risk_score = calculate_risk_score(updated_data)
            new_risk_tier = classify_risk_tier(new_risk_score)
            
            conn = get_db_connection()
            conn.execute(
                """UPDATE constituents SET 
                    name=?, department=?, email=?, grad_year=?, engagement_score=?,
                    last_contact_days=?, gift_count=?, total_giving=?, last_gift_date=?,
                    compliance_flag=?, risk_score=?, risk_tier=?
                   WHERE id=?""",
                (new_name, new_dept, new_email, new_grad_year, new_engagement,
                 new_contact_days, new_gift_count, new_total_giving, 
                 new_last_gift if new_last_gift else None,
                 new_compliance, new_risk_score, new_risk_tier, selected_id),
            )
            conn.commit()
            
            st.success(f"✅ Record updated! New Risk Score: **{new_risk_score}** ({new_risk_tier})")
            st.cache_resource.clear()
            st.rerun()

    # ==================== TAB 3: RECALCULATE RISKS ====================
    with tab3:
        st.markdown('<div class="section-header">Recalculate All Risk Scores</div>', unsafe_allow_html=True)
        
        st.markdown(
            '<div style="background: rgba(255,152,0,0.1); border: 1px solid rgba(255,152,0,0.3); '
            'border-radius: 12px; padding: 16px; margin-bottom: 16px;">'
            '<p style="color: #ff9f43; font-weight: 600; margin: 0;">⚠️ Recalculate Advisory</p>'
            '<p style="color: #8b8fa3; margin: 0.5rem 0 0 0; font-size: 0.85rem;">'
            'This will recalculate risk scores and tiers for all 120 constituents using the current '
            'risk engine algorithm. Existing scores will be overwritten.</p>'
            '</div>',
            unsafe_allow_html=True,
        )
        
        # Show current distribution
        col_r1, col_r2 = st.columns(2)
        with col_r1:
            st.markdown("**Current Distribution:**")
            current_dist = df["risk_tier"].value_counts().reindex(["Critical", "High", "Medium", "Low"], fill_value=0)
            for tier, count in current_dist.items():
                color = {"Critical": "#ff4757", "High": "#ff9f43", "Medium": "#54a0ff", "Low": "#2ed573"}[tier]
                st.markdown(f'<span style="color: {color}; font-weight: 600;">● {tier}:</span> {count}', unsafe_allow_html=True)
        
        with col_r2:
            st.markdown("**Score Statistics:**")
            st.markdown(f"Mean: **{df['risk_score'].mean():.1f}**")
            st.markdown(f"Median: **{df['risk_score'].median():.1f}**")
            st.markdown(f"Std Dev: **{df['risk_score'].std():.1f}**")
            st.markdown(f"Range: **{df['risk_score'].min():.1f}** - **{df['risk_score'].max():.1f}**")

        if st.button("🔄 Recalculate All Risk Scores", use_container_width=True, type="primary"):
            conn = get_db_connection()
            cursor = conn.cursor()
            
            progress = st.progress(0, "Recalculating...")
            updated = 0
            
            for i, (_, row) in enumerate(df.iterrows()):
                constituent_data = {
                    "engagement_score": row["engagement_score"],
                    "last_contact_days": row["last_contact_days"],
                    "gift_count": row["gift_count"],
                    "total_giving": row["total_giving"],
                    "compliance_flag": row["compliance_flag"],
                    "last_gift_date": row["last_gift_date"],
                }
                new_score = calculate_risk_score(constituent_data)
                new_tier = classify_risk_tier(new_score)
                
                cursor.execute(
                    "UPDATE constituents SET risk_score=?, risk_tier=? WHERE id=?",
                    (new_score, new_tier, row["id"]),
                )
                updated += 1
                progress.progress((i + 1) / len(df), f"Processing {i + 1}/{len(df)}...")
            
            conn.commit()
            progress.empty()
            
            st.success(f"✅ Successfully recalculated risk scores for all {updated} constituents!")
            st.cache_resource.clear()
            st.rerun()

        # --- Reset Database ---
        st.markdown("---")
        st.markdown('<div class="section-header">🗃️ Database Reset</div>', unsafe_allow_html=True)
        
        st.markdown(
            '<div style="background: rgba(255,71,87,0.1); border: 1px solid rgba(255,71,87,0.3); '
            'border-radius: 12px; padding: 16px; margin-bottom: 16px;">'
            '<p style="color: #ff4757; font-weight: 600; margin: 0;">🚨 Danger Zone</p>'
            '<p style="color: #8b8fa3; margin: 0.5rem 0 0 0; font-size: 0.85rem;">'
            'This will delete the entire database and re-seed it with fresh sample data. '
            'All manual edits will be lost.</p>'
            '</div>',
            unsafe_allow_html=True,
        )
        
        confirm = st.checkbox("I understand this will delete all data and reset the database")
        if st.button("🗑️ Reset Database", disabled=not confirm, use_container_width=True):
            from db.setup import create_database
            create_database()
            st.cache_resource.clear()
            st.success("✅ Database has been reset with fresh sample data!")
            st.rerun()
