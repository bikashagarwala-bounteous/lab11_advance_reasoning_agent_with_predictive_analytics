import streamlit as st
import pandas as pd
from components.theme import apply_theme
from components.sidebar import render_sidebar
from components.charts import multi_metric_overview, metric_history_chart, METRIC_META
from utils.api import get_dashboard, get_metric_history, post_metric
from utils.state import init_session

st.set_page_config(page_title="Dashboard", page_icon="📊", layout="wide")
apply_theme()
render_sidebar()
init_session()

st.title("Metrics Dashboard")
st.caption("Live chatbot KPIs. Data refreshes when you reload or submit a new data point.")

try:
    dash = get_dashboard()
    history = get_metric_history(limit=120)
except Exception as e:
    st.error(f"Could not load dashboard: {e}")
    st.stop()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Avg Response Time", f"{dash['avg_response_time']:.0f} ms",
          help="Lower is better. Alert fires above 3000 ms.")
c2.metric("Avg Satisfaction", f"{dash['avg_satisfaction']:.2f} / 5",
          help="Higher is better. Alert fires below 2.5.")
c3.metric("Resolution Rate", f"{dash['avg_resolution_rate']*100:.1f}%",
          help="Percentage of queries resolved without escalation.")
c4.metric("Escalation Rate", f"{dash['avg_escalation_rate']*100:.1f}%",
          help="Lower is better. Alert fires above 40%.")

st.divider()

if history:
    st.subheader("Overview — all metrics at a glance")
    st.plotly_chart(multi_metric_overview(history), width='stretch')

    st.divider()
    st.subheader("Drill into a metric")
    selected = st.selectbox(
        "Pick a metric",
        options=list(METRIC_META.keys()),
        format_func=lambda k: METRIC_META[k]["label"],
    )
    st.plotly_chart(metric_history_chart(history, selected), width='stretch')
else:
    st.warning("No history data. Go to Home and seed sample data first.")

st.divider()

with st.expander("Submit a new data point (simulates live ingestion)"):
    with st.form("ingest_form"):
        col1, col2, col3 = st.columns(3)
        rt = col1.number_input("Response Time (ms)", min_value=0.0, value=1200.0, step=50.0)
        sat = col2.number_input("User Satisfaction (1-5)", min_value=1.0, max_value=5.0, value=3.8, step=0.1)
        res = col3.number_input("Resolution Rate (0-1)", min_value=0.0, max_value=1.0, value=0.75, step=0.05)

        col4, col5, col6 = st.columns(3)
        esc = col4.number_input("Escalation Rate (0-1)", min_value=0.0, max_value=1.0, value=0.15, step=0.05)
        sess = col5.number_input("Active Sessions", min_value=0, value=50, step=5)
        mps = col6.number_input("Messages / Session", min_value=0.0, value=6.0, step=0.5)

        submitted = st.form_submit_button("Submit", type="primary", width='stretch')
        if submitted:
            payload = {
                "response_time_ms": rt,
                "user_satisfaction": sat,
                "resolution_rate": res,
                "escalation_rate": esc,
                "active_sessions": sess,
                "messages_per_session": mps,
            }
            try:
                result = post_metric(payload)
                st.success(f"Data point saved (id={result['id']}). Any anomalies will appear in the Alerts page.")
                st.rerun()
            except Exception as e:
                st.error(f"Failed: {e}")

with st.expander("Raw data table"):
    if history:
        df = pd.DataFrame(history)
        df["timestamp"] = pd.to_datetime(df["timestamp"]).dt.strftime("%Y-%m-%d %H:%M")
        st.dataframe(df, width='stretch', height=300)
