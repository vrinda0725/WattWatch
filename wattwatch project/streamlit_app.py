from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="WattWatch", layout="wide")

dashboard_path = Path(__file__).resolve().parent / "wattwatch project" / "app" / "dashboard.html"
html = dashboard_path.read_text(encoding="utf-8")
components.html(html, height=1000, scrolling=True)
