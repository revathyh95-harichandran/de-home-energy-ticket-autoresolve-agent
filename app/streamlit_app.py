"""Entry point: python -m streamlit run app/streamlit_app.py"""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

st.set_page_config(page_title="Support agent", layout="wide")
pages = [st.Page("pages/agent_console.py", title="Agent console"), st.Page("pages/impact.py", title="Impact")]
st.navigation(pages).run()
