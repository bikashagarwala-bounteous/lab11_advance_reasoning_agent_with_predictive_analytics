import uuid
import streamlit as st


def init_session():
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())[:8]
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "last_reasoning" not in st.session_state:
        st.session_state.last_reasoning = []
    if "last_summary" not in st.session_state:
        st.session_state.last_summary = None
    if "live_alerts" not in st.session_state:
        st.session_state.live_alerts = []
    if "alert_listener_started" not in st.session_state:
        st.session_state.alert_listener_started = False


def push_live_alert(alert: dict):
    if "live_alerts" not in st.session_state:
        st.session_state.live_alerts = []
    existing_ids = {a["id"] for a in st.session_state.live_alerts}
    if alert.get("id") not in existing_ids:
        st.session_state.live_alerts.insert(0, alert)
        if len(st.session_state.live_alerts) > 20:
            st.session_state.live_alerts = st.session_state.live_alerts[:20]