import asyncio
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.core.config import settings
from app.core.logging import logger
from app.core.alert_bus import alert_bus
from app.db.models import MetricEntry, Alert
from app.schemas.alerts import AlertRecord

ANOMALY_TYPES = ["normal", "performance", "satisfaction", "escalation", "combined"]

_model: RandomForestClassifier | None = None
_scaler: StandardScaler | None = None


def _build_training_data():
    np.random.seed(42)
    n = 500

    normal = pd.DataFrame({
        "response_time_ms": np.random.normal(1200, 200, n),
        "user_satisfaction": np.random.normal(3.8, 0.4, n),
        "resolution_rate": np.random.normal(0.75, 0.08, n),
        "escalation_rate": np.random.normal(0.15, 0.05, n),
        "active_sessions": np.random.normal(50, 15, n),
        "messages_per_session": np.random.normal(6, 1.5, n),
        "label": 0,
    })

    perf = pd.DataFrame({
        "response_time_ms": np.random.normal(4500, 500, 100),
        "user_satisfaction": np.random.normal(3.5, 0.5, 100),
        "resolution_rate": np.random.normal(0.65, 0.1, 100),
        "escalation_rate": np.random.normal(0.2, 0.07, 100),
        "active_sessions": np.random.normal(70, 20, 100),
        "messages_per_session": np.random.normal(7, 2, 100),
        "label": 1,
    })

    sat = pd.DataFrame({
        "response_time_ms": np.random.normal(1300, 200, 100),
        "user_satisfaction": np.random.normal(1.8, 0.4, 100),
        "resolution_rate": np.random.normal(0.45, 0.1, 100),
        "escalation_rate": np.random.normal(0.3, 0.08, 100),
        "active_sessions": np.random.normal(45, 10, 100),
        "messages_per_session": np.random.normal(5, 1, 100),
        "label": 2,
    })

    esc = pd.DataFrame({
        "response_time_ms": np.random.normal(1400, 250, 100),
        "user_satisfaction": np.random.normal(2.8, 0.5, 100),
        "resolution_rate": np.random.normal(0.4, 0.1, 100),
        "escalation_rate": np.random.normal(0.55, 0.1, 100),
        "active_sessions": np.random.normal(50, 15, 100),
        "messages_per_session": np.random.normal(8, 2, 100),
        "label": 3,
    })

    combined = pd.DataFrame({
        "response_time_ms": np.random.normal(5000, 600, 100),
        "user_satisfaction": np.random.normal(1.5, 0.3, 100),
        "resolution_rate": np.random.normal(0.3, 0.08, 100),
        "escalation_rate": np.random.normal(0.6, 0.1, 100),
        "active_sessions": np.random.normal(90, 20, 100),
        "messages_per_session": np.random.normal(10, 2, 100),
        "label": 4,
    })

    return pd.concat([normal, perf, sat, esc, combined], ignore_index=True)


def _train_model():
    global _model, _scaler
    df = _build_training_data()
    features = ["response_time_ms", "user_satisfaction", "resolution_rate",
                 "escalation_rate", "active_sessions", "messages_per_session"]

    X = df[features].values
    y = df["label"].values

    _scaler = StandardScaler()
    X_scaled = _scaler.fit_transform(X)

    _model = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
    _model.fit(X_scaled, y)
    logger.info("Anomaly detection model trained")


async def ensure_model_ready():
    global _model
    if _model is None:
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, _train_model)


def _classify_metric(features: list[float]) -> tuple[int, float]:
    if _model is None or _scaler is None:
        return 0, 1.0
    X = _scaler.transform([features])
    label = int(_model.predict(X)[0])
    proba = float(_model.predict_proba(X)[0][label])
    return label, proba


def _rule_based_check(metric: dict) -> list[dict]:
    issues = []

    if metric["response_time_ms"] > settings.alert_threshold_response_time:
        issues.append({
            "metric": "response_time_ms",
            "value": metric["response_time_ms"],
            "threshold": settings.alert_threshold_response_time,
            "severity": "high" if metric["response_time_ms"] > settings.alert_threshold_response_time * 1.5 else "medium",
            "message": f"Response time {metric['response_time_ms']:.0f}ms exceeds threshold of {settings.alert_threshold_response_time:.0f}ms",
        })

    if metric["user_satisfaction"] < settings.alert_threshold_satisfaction:
        issues.append({
            "metric": "user_satisfaction",
            "value": metric["user_satisfaction"],
            "threshold": settings.alert_threshold_satisfaction,
            "severity": "high" if metric["user_satisfaction"] < 2.0 else "medium",
            "message": f"User satisfaction {metric['user_satisfaction']:.2f} below threshold {settings.alert_threshold_satisfaction}",
        })

    if metric["escalation_rate"] > settings.alert_threshold_escalation:
        issues.append({
            "metric": "escalation_rate",
            "value": metric["escalation_rate"],
            "threshold": settings.alert_threshold_escalation,
            "severity": "high" if metric["escalation_rate"] > 0.6 else "medium",
            "message": f"Escalation rate {metric['escalation_rate']:.1%} above threshold {settings.alert_threshold_escalation:.1%}",
        })

    return issues


async def check_and_alert(metric_record: MetricEntry, db: AsyncSession):
    await ensure_model_ready()

    features = [
        metric_record.response_time_ms,
        metric_record.user_satisfaction,
        metric_record.resolution_rate,
        metric_record.escalation_rate,
        metric_record.active_sessions,
        metric_record.messages_per_session,
    ]

    label, confidence = _classify_metric(features)
    anomaly_type = ANOMALY_TYPES[label]

    metric_dict = {
        "response_time_ms": metric_record.response_time_ms,
        "user_satisfaction": metric_record.user_satisfaction,
        "resolution_rate": metric_record.resolution_rate,
        "escalation_rate": metric_record.escalation_rate,
    }

    rule_issues = _rule_based_check(metric_dict)

    if label == 0 and not rule_issues:
        return

    if rule_issues:
        for issue in rule_issues:
            alert = Alert(
                metric=issue["metric"],
                value=issue["value"],
                threshold=issue["threshold"],
                severity=issue["severity"],
                message=issue["message"],
                anomaly_type=anomaly_type,
            )
            db.add(alert)
            await db.commit()
            await db.refresh(alert)

            alert_payload = {
                "id": alert.id,
                "timestamp": alert.timestamp.isoformat(),
                "metric": alert.metric,
                "value": alert.value,
                "threshold": alert.threshold,
                "severity": alert.severity,
                "message": alert.message,
                "anomaly_type": alert.anomaly_type,
            }
            await alert_bus.publish(alert_payload)
            logger.warning(f"Alert fired: {alert.message}")

    elif label != 0 and confidence > 0.7:
        alert = Alert(
            metric="combined_metrics",
            value=confidence,
            threshold=0.7,
            severity="medium",
            message=f"ML model detected {anomaly_type} anomaly (confidence: {confidence:.1%})",
            anomaly_type=anomaly_type,
        )
        db.add(alert)
        await db.commit()
        await db.refresh(alert)

        await alert_bus.publish({
            "id": alert.id,
            "timestamp": alert.timestamp.isoformat(),
            "metric": alert.metric,
            "value": alert.value,
            "threshold": alert.threshold,
            "severity": alert.severity,
            "message": alert.message,
            "anomaly_type": alert.anomaly_type,
        })


async def get_prescriptive_actions(db: AsyncSession) -> list[dict]:
    result = await db.execute(
        select(Alert).order_by(desc(Alert.timestamp)).limit(10)
    )
    recent_alerts = result.scalars().all()

    if not recent_alerts:
        return [{"priority": "low", "action": "No issues detected", "reason": "All metrics normal", "expected_impact": "N/A"}]

    actions = []
    seen_types = set()

    for alert in recent_alerts:
        if alert.anomaly_type in seen_types:
            continue
        seen_types.add(alert.anomaly_type)

        if alert.metric == "response_time_ms":
            actions.append({
                "priority": alert.severity,
                "action": "Scale up backend compute resources or optimize query performance",
                "reason": alert.message,
                "expected_impact": "Reduce response time by 30-50%",
            })
        elif alert.metric == "user_satisfaction":
            actions.append({
                "priority": alert.severity,
                "action": "Review recent bot responses and update training data for low-rated interactions",
                "reason": alert.message,
                "expected_impact": "Improve satisfaction score by 0.5-1.0 points within a week",
            })
        elif alert.metric == "escalation_rate":
            actions.append({
                "priority": alert.severity,
                "action": "Retrain bot on top escalation topics; add fallback responses",
                "reason": alert.message,
                "expected_impact": "Reduce escalation by 15-25%",
            })
        elif alert.anomaly_type == "combined":
            actions.append({
                "priority": "high",
                "action": "Immediate review: multiple metrics degraded. Check system health and recent deployments.",
                "reason": alert.message,
                "expected_impact": "Prevent further degradation across all KPIs",
            })

    return actions