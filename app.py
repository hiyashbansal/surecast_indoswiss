"""
app.py – SURECast main entry point.
Run with: streamlit run app.py
"""

import streamlit as st
import sys
from pathlib import Path

# Make project root importable
sys.path.insert(0, str(Path(__file__).parent))

from modules.database import init_db
from pages import signal_entry, scenario_dialogue, forecast_library

st.set_page_config(
    page_title="SURECast",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    /* Sidebar header */
    [data-testid="stSidebar"] { background: #0f172a; }
    [data-testid="stSidebar"] * { color: #e2e8f0 !important; }
    /* Metric cards */
    [data-testid="stMetric"] { background: #f8fafc; border-radius: 8px; padding: 0.5rem 0.8rem; }
    /* Containers */
    [data-testid="stVerticalBlockBorderWrapper"] { border-radius: 8px !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Initialise DB ─────────────────────────────────────────────────────────────
init_db()

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("# 📡 SURECast")
    st.caption("Disruption-Aware Demand Forecasting")
    st.divider()

    page = st.radio(
        "Navigation",
        ["Signal Entry", "Scenario Dialogue", "Forecast Library"],
        key="nav",
    )

    st.divider()
    st.markdown("### ⚙️ API Settings")
    api_key = st.text_input(
        "Gemini API Key",
        type="password",
        value=st.session_state.get("gemini_api_key", ""),
        help="Get a free key at https://aistudio.google.com",
    )
    if api_key:
        st.session_state["gemini_api_key"] = api_key
        st.success("API key set")

    st.divider()
    st.caption("**ECIS Action Design Research Prototype**")
    st.caption("Not for production use.")

    if st.button("🔄 Reset Session", use_container_width=True):
        keys_to_clear = [
            "disruption_info", "demand_stats", "retrieved_events",
            "initial_scenarios", "dialogue_history", "revised_scenarios",
            "selected_scenario", "commitment", "dialogue_step",
            "elicitation_questions", "key_uncertainties", "revision_summary",
        ]
        for k in keys_to_clear:
            st.session_state.pop(k, None)
        st.rerun()

# ── Page routing ──────────────────────────────────────────────────────────────
if page == "Signal Entry":
    signal_entry.render()
elif page == "Scenario Dialogue":
    scenario_dialogue.render()
elif page == "Forecast Library":
    forecast_library.render()
