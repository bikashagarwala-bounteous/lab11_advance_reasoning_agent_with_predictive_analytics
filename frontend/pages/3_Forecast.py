import streamlit as st
from components.theme import apply_theme
from components.sidebar import render_sidebar
from components.charts import forecast_chart, METRIC_META
from utils.api import get_forecast, get_metric_history
from utils.state import init_session

st.set_page_config(page_title="Forecast", page_icon="📈", layout="wide")
apply_theme()
render_sidebar()
init_session()

st.title("Time-Series Forecast")
st.caption("Prophet forecasts the next N days for any metric. The shaded band is the 80% confidence interval.")

left, right = st.columns([1, 3])

with left:
    st.subheader("Settings")
    metric = st.selectbox(
        "Metric",
        options=list(METRIC_META.keys()),
        format_func=lambda k: METRIC_META[k]["label"],
    )
    periods = st.slider("Forecast horizon (days)", min_value=3, max_value=30, value=7)
    run = st.button("Run forecast", type="primary", width='stretch')

with right:
    if run:
        try:
            history = get_metric_history(limit=500)
            if len(history) < 10:
                st.warning("Need at least 10 data points. Seed sample data from the Home page first.")
            else:
                with st.spinner(f"Fitting Prophet on {len(history)} records..."):
                    forecast = get_forecast(metric, periods)

                st.subheader(f"{METRIC_META[metric]['label']} — {periods}-day outlook")

                tcol1, tcol2, tcol3 = st.columns(3)
                tcol1.metric("Trend", forecast["trend"].title())
                fcast_vals = forecast["forecast"]
                tcol2.metric("Forecast end value",
                             f"{fcast_vals[-1]['yhat']:.2f} {METRIC_META[metric]['unit']}")
                band_width = fcast_vals[-1]["yhat_upper"] - fcast_vals[-1]["yhat_lower"]
                tcol3.metric("Uncertainty band (day 7)",
                             f"±{band_width/2:.2f} {METRIC_META[metric]['unit']}")

                st.plotly_chart(forecast_chart(history, forecast, metric), width='stretch')

                st.info(f"**Insight:** {forecast['insight']}")

                with st.expander("Forecast table"):
                    import pandas as pd
                    df = pd.DataFrame(fcast_vals)
                    mult = 100 if METRIC_META[metric]["unit"] == "%" else 1
                    for col in ["yhat", "yhat_lower", "yhat_upper"]:
                        df[col] = (df[col] * mult).round(2)
                    df.columns = ["Date", f"Forecast ({METRIC_META[metric]['unit']})", "Lower bound", "Upper bound"]
                    st.dataframe(df, width='stretch')

        except Exception as e:
            st.error(f"Forecast failed: {e}")
    else:
        st.info("Pick a metric and click **Run forecast** to see predictions.")

        st.subheader("How the forecast works")
        st.markdown("""
**Prophet** is Meta's open-source forecasting library built for business time-series data.

It decomposes your metric into three components:
- **Trend** — the overall direction (up, down, flat)
- **Seasonality** — repeating weekly patterns in your data
- **Residuals** — noise and unexpected events

The shaded area on the chart is the **80% confidence band** — the model is 80% sure the actual value will 
fall inside it. A narrow band means the model is confident; a wide band means more uncertainty.

**What to do with the trend:**
| Metric | Increasing | Decreasing |
|---|---|---|
| Response time | Scale up infra | Good |
| Satisfaction | Good | Review bot responses |
| Escalation rate | Retrain bot | Good |
| Resolution rate | Good | Investigate failures |
        """)
