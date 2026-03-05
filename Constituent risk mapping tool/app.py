"""
Constituent Risk Mapping Tool
Main Streamlit Application Entry Point
"""

import streamlit as st
import sqlite3
import os
import sys
import pandas as pd

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "constituent_risk.db")

# Auto-create DB on first run
if not os.path.exists(DB_PATH):
    sys.path.insert(0, BASE_DIR)
    from db.setup import create_database
    create_database()

# --- Page Config ---
st.set_page_config(
    page_title="Constituent Risk Mapping Tool",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Custom CSS ---
st.markdown("""
<style>
    /* Import Google Font */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
    
    * { font-family: 'Inter', sans-serif; }
    
    /* Main container */
    .main .block-container {
        padding-top: 1.5rem;
        padding-bottom: 1rem;
        max-width: 1400px;
    }
    
    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f0c29 0%, #1a1a3e 50%, #24243e 100%);
    }
    
    [data-testid="stSidebar"] .stMarkdown h1 {
        background: linear-gradient(135deg, #6C63FF, #a78bfa);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 800;
        font-size: 1.5rem;
    }
    
    /* KPI Card styling */
    .kpi-card {
        background: linear-gradient(135deg, #1a1d29 0%, #252836 100%);
        border: 1px solid rgba(108, 99, 255, 0.2);
        border-radius: 16px;
        padding: 1.25rem 1.5rem;
        text-align: center;
        transition: all 0.3s ease;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
    }
    .kpi-card:hover {
        border-color: rgba(108, 99, 255, 0.5);
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(108, 99, 255, 0.15);
    }
    .kpi-label {
        color: #8b8fa3;
        font-size: 0.8rem;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 1.2px;
        margin-bottom: 0.3rem;
    }
    .kpi-value {
        font-size: 2rem;
        font-weight: 800;
        margin: 0.2rem 0;
    }
    .kpi-delta {
        font-size: 0.75rem;
        font-weight: 500;
    }
    
    /* Risk tier badges */
    .tier-critical { 
        background: linear-gradient(135deg, #ff4757, #ff6b81);
        color: white; padding: 4px 12px; border-radius: 20px;
        font-weight: 600; font-size: 0.75rem; letter-spacing: 0.5px;
    }
    .tier-high { 
        background: linear-gradient(135deg, #ff9f43, #feca57);
        color: #1a1d29; padding: 4px 12px; border-radius: 20px;
        font-weight: 600; font-size: 0.75rem; letter-spacing: 0.5px;
    }
    .tier-medium { 
        background: linear-gradient(135deg, #54a0ff, #48dbfb);
        color: #1a1d29; padding: 4px 12px; border-radius: 20px;
        font-weight: 600; font-size: 0.75rem; letter-spacing: 0.5px;
    }
    .tier-low { 
        background: linear-gradient(135deg, #2ed573, #7bed9f);
        color: #1a1d29; padding: 4px 12px; border-radius: 20px;
        font-weight: 600; font-size: 0.75rem; letter-spacing: 0.5px;
    }
    
    /* Section headers */
    .section-header {
        font-size: 1.15rem;
        font-weight: 700;
        color: #FAFAFA;
        margin: 1.5rem 0 0.75rem 0;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid rgba(108, 99, 255, 0.3);
    }
    
    /* Plotly chart containers */
    .stPlotlyChart {
        border-radius: 12px;
        overflow: hidden;
    }
    
    /* Dataframe styling */
    [data-testid="stDataFrame"] {
        border-radius: 12px;
        overflow: hidden;
    }
    
    /* Button styling */
    .stButton > button {
        background: linear-gradient(135deg, #6C63FF, #a78bfa);
        color: white;
        border: none;
        border-radius: 10px;
        font-weight: 600;
        padding: 0.5rem 1.5rem;
        transition: all 0.3s ease;
    }
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 15px rgba(108, 99, 255, 0.4);
    }
    
    /* Radio/selectbox styling */
    .stRadio > div { gap: 0.5rem; }
    
    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px 8px 0 0;
        padding: 8px 20px;
    }
    
    /* Hide Streamlit branding */
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
    
    /* Page header */
    .page-header {
        background: linear-gradient(135deg, rgba(108, 99, 255, 0.1), rgba(167, 139, 250, 0.05));
        border: 1px solid rgba(108, 99, 255, 0.15);
        border-radius: 16px;
        padding: 1.25rem 1.75rem;
        margin-bottom: 1.5rem;
    }
    .page-header h2 {
        margin: 0;
        font-weight: 700;
        background: linear-gradient(135deg, #6C63FF, #a78bfa);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .page-header p {
        color: #8b8fa3;
        margin: 0.25rem 0 0 0;
        font-size: 0.9rem;
    }
</style>
""", unsafe_allow_html=True)


# --- DB Helper ---
@st.cache_resource
def get_db_connection():
    """Get a cached database connection."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def load_constituents():
    """Load all constituents as a DataFrame."""
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT * FROM constituents ORDER BY risk_score DESC", conn)
    return df


def load_scenarios():
    """Load all risk scenarios as a DataFrame."""
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT * FROM risk_scenarios ORDER BY category, weight DESC", conn)
    return df


# --- Sidebar Navigation ---
with st.sidebar:
    st.markdown("# 🎯 Risk Mapper")
    st.markdown("---")
    
    page = st.radio(
        "Navigation",
        [
            "📊 Executive Dashboard",
            "👤 Risk Profiles",
            "⚡ Scenario Explorer",
            "📋 Meeting Prep",
            "⚙️ Data Management",
        ],
        label_visibility="collapsed",
    )
    
    st.markdown("---")
    st.markdown(
        '<p style="color: #8b8fa3; font-size: 0.75rem; text-align: center;">'
        'Constituent Risk Mapping Tool v1.0<br>'
        'University Advancement Office</p>',
        unsafe_allow_html=True,
    )


# --- Page Routing ---
if page == "📊 Executive Dashboard":
    from views.executive_dashboard import render
    render(load_constituents, load_scenarios)

elif page == "👤 Risk Profiles":
    from views.risk_profiles import render
    render(load_constituents, load_scenarios, get_db_connection)

elif page == "⚡ Scenario Explorer":
    from views.scenario_explorer import render
    render(load_constituents, load_scenarios)

elif page == "📋 Meeting Prep":
    from views.meeting_prep import render
    render(load_constituents, load_scenarios, get_db_connection)

elif page == "⚙️ Data Management":
    from views.data_management import render
    render(load_constituents, load_scenarios, get_db_connection, DB_PATH)
