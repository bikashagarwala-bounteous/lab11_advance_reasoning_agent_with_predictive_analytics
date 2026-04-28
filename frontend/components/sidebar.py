import streamlit as st
from utils.api import health_check
from utils.state import init_session


def render_sidebar():
    init_session()

    with st.sidebar:
        st.markdown("## Business Advisor")
        st.divider()

        alive = health_check()
        if alive:
            st.success("Backend connected")
        else:
            st.error("Backend offline")
            st.caption("Start: `uvicorn app.main:app --reload`")

        st.divider()
        st.caption(f"Session: `{st.session_state.session_id}`")

        if st.button("New session", width='stretch'):
            import uuid
            st.session_state.session_id = str(uuid.uuid4())[:8]
            st.session_state.messages = []
            st.session_state.last_reasoning = []
            st.session_state.last_summary = None
            st.rerun()

        st.divider()
        st.caption("Pages")
        st.page_link("app.py", label="Home", icon="🏠")
        st.page_link("pages/1_Chat.py", label="Chat Advisor", icon="💬")
        st.page_link("pages/2_Dashboard.py", label="Dashboard", icon="📊")
        st.page_link("pages/3_Forecast.py", label="Forecast", icon="📈")
        st.page_link("pages/4_Alerts.py", label="Alerts", icon="🔔")