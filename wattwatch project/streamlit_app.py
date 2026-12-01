
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

# Project paths
BASE_DIR = Path(__file__).resolve().parent
DASHBOARD_PATH = BASE_DIR / "app" / "dashboard.html"

# Streamlit page configuration
st.set_page_config(
    page_title="WattWatch | Energy Intelligence",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Load the existing dashboard
if not DASHBOARD_PATH.exists():
    st.error("Dashboard file not found.")
    st.info(
        "Expected location: app/dashboard.html"
    )
    st.stop()

dashboard_html = DASHBOARD_PATH.read_text(
    encoding="utf-8"
)

# Display the existing interactive dashboard
components.html(
    dashboard_html,
    height=1500,
    scrolling=True
)
