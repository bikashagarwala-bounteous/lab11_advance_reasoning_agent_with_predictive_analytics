import time
import streamlit as st
from components.theme import apply_theme
from components.sidebar import render_sidebar
from components.charts import alert_severity_chart
from utils.api import get_alerts, get_prescriptive
from utils.alert_listener import start_listener, drain_alerts
from utils.state import init_session, push_live_alert

st.set_page_config(page_title="Alerts", page_icon="🔔", layout="wide")
apply_theme()
render_sidebar()
init_session()

start_listener()

new_alerts = drain_alerts()
for a in new_alerts:
    push_live_alert(a)

st.title("Alerts & Prescriptive Actions")
st.caption("Alerts fire in real time when anomalies are detected. The panel on the right tells you what to do next.")

left, right = st.columns([3, 2])

with left:
    live_alerts = st.session_state.live_alerts

    if live_alerts:
        st.subheader(f"Live alerts this session ({len(live_alerts)})")
        for alert in live_alerts:
            sev = alert.get("severity", "medium")
            icon = "🔴" if sev == "high" else "🟡" if sev == "medium" else "🟢"
            ts = str(alert.get("timestamp", ""))[:19].replace("T", " ")
            with st.container(border=True):
                cols = st.columns([1, 5, 2])
                cols[0].markdown(f"### {icon}")
                cols[1].markdown(f"**{alert['message']}**")
                cols[2].caption(ts)
                metric_col, val_col, thresh_col = st.columns(3)
                metric_col.metric("Metric", alert.get("metric", "-"))
                val_col.metric("Value", f"{alert.get('value', 0):.2f}")
                thresh_col.metric("Threshold", f"{alert.get('threshold', 0):.2f}")
    else:
        st.info("No live alerts this session. Submit a metric with bad values on the Dashboard to trigger one.")

    st.divider()
    st.subheader("Historical alerts")

    try:
        all_alerts = get_alerts(limit=50)
    except Exception as e:
        st.error(f"Could not load alerts: {e}")
        all_alerts = []

    if all_alerts:
        st.plotly_chart(alert_severity_chart(all_alerts), width='stretch')

        for alert in all_alerts[:15]:
            sev = alert.get("severity", "medium")
            color = "red" if sev == "high" else "orange" if sev == "medium" else "green"
            ts = str(alert.get("timestamp", ""))[:19].replace("T", " ")
            st.markdown(
                f":{color}[**{sev.upper()}**] `{ts}` — {alert['message']} "
                f"*(type: {alert.get('anomaly_type', '-')})*"
            )
    else:
        st.caption("No historical alerts found.")

with right:
    st.subheader("What to do next")
    st.caption("Prescriptive actions based on recent alerts.")

    try:
        actions = get_prescriptive()
    except Exception as e:
        st.error(f"Could not load actions: {e}")
        actions = []

    if actions:
        for i, action in enumerate(actions, 1):
            priority = action.get("priority", "low")
            border_color = "#E74C3C" if priority == "high" else "#F39C12" if priority == "medium" else "#2ECC71"
            with st.container(border=True):
                p_col, t_col = st.columns([1, 5])
                p_col.markdown(f"**#{i}**")
                t_col.markdown(
                    f"**Priority: {priority.upper()}**  \n{action['action']}"
                )
                st.caption(f"Why: {action['reason']}")
                st.caption(f"Expected impact: {action['expected_impact']}")
    else:
        st.success("No actions needed — all metrics look healthy.")

    st.divider()
    st.subheader("Detection method")
    st.markdown("""
Two layers run on every data point:

**Rule-based checks** fire immediately when a metric crosses a fixed threshold:
- Response time > 3000 ms
- Satisfaction < 2.5
- Escalation rate > 40%

**RandomForest classifier** looks at all 6 metrics together to detect compound anomalies 
that no single rule would catch — for example, moderately bad values across all metrics at once.
It's trained on synthetic labeled data with 5 classes: normal, performance issue, satisfaction issue, 
escalation issue, and combined degradation.
    """)

    st.divider()
    if st.button("Refresh alerts", width='stretch'):
        st.rerun()

    auto = st.toggle("Auto-refresh every 10s")
    if auto:
        time.sleep(10)
        st.rerun()
