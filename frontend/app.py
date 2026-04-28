import streamlit as st
from components.theme import apply_theme
from components.sidebar import render_sidebar
from utils.api import health_check, get_dashboard, seed_data

st.set_page_config(
    page_title="Business Advisor",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()
render_sidebar()

st.title("Intelligent Business Advisor")
st.caption("Reasoning-based AI advisor with time-series forecasting and anomaly detection for chatbot operations.")

st.divider()

col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("What this does")
    st.markdown("""
**Chat Advisor** — Ask business questions. The AI explores 3 reasoning branches (Tree-of-Thought), 
scores each one, picks the best path, and gives you a clear recommendation. Every 5 turns it auto-summarizes 
the conversation so context is never lost.

**Dashboard** — Live view of your chatbot's KPIs: response time, satisfaction, resolution and escalation rates. 
Seeded with 60 days of sample data so you can explore right away.

**Forecast** — Prophet model predicts the next 7 days for any metric, with a confidence band showing 
the likely range. Trend direction is highlighted so you know what's coming.

**Alerts** — RandomForest classifier + rule-based checks run on every new data point. When something's wrong, 
the alert appears on this dashboard in real time via SSE. The prescriptive panel tells you exactly what to do.
    """)

with col2:
    st.subheader("Quick start")

    if health_check():
        try:
            dash = get_dashboard()
            if dash["total_records"] == 0:
                st.warning("No data yet. Seed sample data to get started.")
                if st.button("Seed 60 days of sample data", width='stretch', type="primary"):
                    with st.spinner("Seeding..."):
                        result = seed_data(60)
                    st.success(f"Seeded {result['seeded']} records.")
                    st.rerun()
            else:
                st.metric("Records in DB", dash["total_records"])
                st.metric("Avg Satisfaction", f"{dash['avg_satisfaction']:.2f} / 5")
                st.metric("Avg Response Time", f"{dash['avg_response_time']:.0f} ms")

                if st.button("Re-seed data", width='stretch'):
                    with st.spinner("Seeding..."):
                        seed_data(60)
                    st.rerun()
        except Exception as e:
            st.error(f"Could not reach backend: {e}")
    else:
        st.error("Backend is not running.")
        st.code("cd backend\nuvicorn app.main:app --reload --port 8000")
