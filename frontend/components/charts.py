import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

# COLORS = {
#     "primary": "#4F8EF7",
#     "success": "#2ECC71",
#     "warning": "#F39C12",
#     "danger": "#E74C3C",
#     "neutral": "#95A5A6",
#     "bg": "#1E1E2E",
#     "surface": "#2A2A3E",
#     "text": "#E0E0E0",
# }

COLORS = {
    "primary": "rgba(79, 142, 247, 1.0)",
    "success": "rgba(46, 204, 113, 1.0)",
    "warning": "rgba(243, 156, 18, 1.0)",
    "danger": "rgba(231, 76, 60, 1.0)",
    "neutral": "rgba(149, 165, 166, 1.0)",
    "bg": "rgba(30, 30, 46, 1.0)",
    "surface": "rgba(42, 42, 62, 1.0)",
    "text": "rgba(224, 224, 224, 1.0)",
}

METRIC_META = {
    "response_time_ms": {"label": "Response Time", "unit": "ms", "good": "low", "color": COLORS["primary"]},
    "user_satisfaction": {"label": "User Satisfaction", "unit": "/5", "good": "high", "color": COLORS["success"]},
    "resolution_rate": {"label": "Resolution Rate", "unit": "%", "good": "high", "color": COLORS["success"]},
    "escalation_rate": {"label": "Escalation Rate", "unit": "%", "good": "low", "color": COLORS["danger"]},
    "active_sessions": {"label": "Active Sessions", "unit": "", "good": "neutral", "color": COLORS["primary"]},
    "messages_per_session": {"label": "Msgs / Session", "unit": "", "good": "neutral", "color": COLORS["neutral"]},
}


def _base_layout(title: str = "") -> dict:
    return dict(
        title=dict(text=title, font=dict(size=15, color=COLORS["text"])),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=COLORS["text"], size=12),
        margin=dict(l=40, r=20, t=40, b=40),
        xaxis=dict(gridcolor="#333355", zeroline=False),
        yaxis=dict(gridcolor="#333355", zeroline=False),
    )


def metric_history_chart(records: list, metric: str) -> go.Figure:
    df = pd.DataFrame(records)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    meta = METRIC_META[metric]

    multiplier = 100 if meta["unit"] == "%" else 1
    df["y"] = df[metric] * multiplier

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["timestamp"], y=df["y"],
        mode="lines",
        line=dict(color=meta["color"], width=2),
        fill="tozeroy",
        fillcolor=meta["color"],
        name=meta["label"],
        hovertemplate=f"%{{x|%b %d}}<br>{meta['label']}: %{{y:.1f}}{meta['unit']}<extra></extra>",
    ))

    layout = _base_layout(f"{meta['label']} over time")
    layout["yaxis"]["title"] = f"{meta['label']} ({meta['unit']})" if meta["unit"] else meta["label"]
    fig.update_layout(**layout)
    return fig


def forecast_chart(history: list, forecast: dict, metric: str) -> go.Figure:
    meta = METRIC_META.get(metric, {"label": metric, "unit": "", "color": COLORS["primary"]})
    multiplier = 100 if meta.get("unit") == "%" else 1

    df_hist = pd.DataFrame(history)
    df_hist["timestamp"] = pd.to_datetime(df_hist["timestamp"])
    df_fcast = pd.DataFrame(forecast["forecast"])
    df_fcast["ds"] = pd.to_datetime(df_fcast["ds"])

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=df_hist["timestamp"],
        y=df_hist[metric] * multiplier,
        mode="lines",
        name="Historical",
        line=dict(color=COLORS["neutral"], width=1.5),
        hovertemplate="%{x|%b %d}<br>Actual: %{y:.1f}<extra></extra>",
    ))

    fig.add_trace(go.Scatter(
        x=pd.concat([df_fcast["ds"], df_fcast["ds"][::-1]]),
        y=pd.concat([df_fcast["yhat_upper"] * multiplier, df_fcast["yhat_lower"][::-1] * multiplier]),
        fill="toself",
        fillcolor=meta["color"],
        line=dict(color="rgba(0,0,0,0)"),
        name="80% confidence band",
        hoverinfo="skip",
    ))

    fig.add_trace(go.Scatter(
        x=df_fcast["ds"],
        y=df_fcast["yhat"] * multiplier,
        mode="lines+markers",
        name="Forecast",
        line=dict(color=meta["color"], width=2, dash="dash"),
        marker=dict(size=6),
        hovertemplate="%{x|%b %d}<br>Forecast: %{y:.1f}<extra></extra>",
    ))

    trend_color = COLORS["danger"] if forecast["trend"] == "increasing" and meta.get("good") == "low" else \
                  COLORS["success"] if forecast["trend"] == "increasing" and meta.get("good") == "high" else \
                  COLORS["warning"]

    fig.add_annotation(
        x=0.02, y=0.97, xref="paper", yref="paper",
        text=f"Trend: {forecast['trend'].upper()}",
        showarrow=False,
        bgcolor=trend_color,
        bordercolor=trend_color,
        font=dict(color=trend_color, size=11),
        borderwidth=1, borderpad=4,
    )

    layout = _base_layout(f"{meta['label']} — 7-day Forecast")
    layout["yaxis"]["title"] = meta["label"]
    layout["legend"] = dict(orientation="h", y=-0.15)
    fig.update_layout(**layout)
    return fig


def multi_metric_overview(records: list) -> go.Figure:
    df = pd.DataFrame(records)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp")

    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=[
            "Response Time (ms)",
            "User Satisfaction (/5)",
            "Resolution vs Escalation Rate (%)",
            "Active Sessions",
        ],
        vertical_spacing=0.18,
        horizontal_spacing=0.12,
    )

    fig.add_trace(go.Scatter(
        x=df["timestamp"], y=df["response_time_ms"],
        line=dict(color=COLORS["primary"], width=2), name="Response Time",
        hovertemplate="%{y:.0f} ms<extra></extra>",
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=df["timestamp"], y=df["user_satisfaction"],
        line=dict(color=COLORS["success"], width=2), name="Satisfaction",
        hovertemplate="%{y:.2f}/5<extra></extra>",
    ), row=1, col=2)

    fig.add_trace(go.Scatter(
        x=df["timestamp"], y=df["resolution_rate"] * 100,
        line=dict(color=COLORS["success"], width=2), name="Resolution %",
        hovertemplate="Resolution: %{y:.1f}%<extra></extra>",
    ), row=2, col=1)
    fig.add_trace(go.Scatter(
        x=df["timestamp"], y=df["escalation_rate"] * 100,
        line=dict(color=COLORS["danger"], width=2, dash="dot"), name="Escalation %",
        hovertemplate="Escalation: %{y:.1f}%<extra></extra>",
    ), row=2, col=1)

    fig.add_trace(go.Bar(
        x=df["timestamp"], y=df["active_sessions"],
        marker_color=COLORS["primary"], name="Sessions",
        hovertemplate="%{y} sessions<extra></extra>",
    ), row=2, col=2)

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=COLORS["text"], size=11),
        showlegend=True,
        legend=dict(orientation="h", y=-0.12, font=dict(size=10)),
        margin=dict(l=40, r=20, t=50, b=60),
        height=480,
    )
    for i in range(1, 5):
        row, col = (1, i) if i <= 2 else (2, i - 2)
        fig.update_xaxes(gridcolor="#333355", zeroline=False, row=row, col=col)
        fig.update_yaxes(gridcolor="#333355", zeroline=False, row=row, col=col)

    return fig


def alert_severity_chart(alerts: list) -> go.Figure:
    if not alerts:
        fig = go.Figure()
        fig.update_layout(**_base_layout("No alerts to display"))
        return fig

    df = pd.DataFrame(alerts)
    counts = df.groupby(["metric", "severity"]).size().reset_index(name="count")

    color_map = {"high": COLORS["danger"], "medium": COLORS["warning"], "low": COLORS["success"]}
    fig = px.bar(
        counts, x="metric", y="count", color="severity",
        color_discrete_map=color_map,
        barmode="stack",
    )
    layout = _base_layout("Alert Breakdown by Metric and Severity")
    layout["xaxis"]["title"] = "Metric"
    layout["yaxis"]["title"] = "Number of Alerts"
    layout["legend"] = dict(title="Severity")
    fig.update_layout(**layout)
    return fig