import httpx
import os
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")
TIMEOUT = 60.0


def get_client() -> httpx.Client:
    return httpx.Client(base_url=BASE_URL, timeout=TIMEOUT)


def post_chat(session_id: str, message: str) -> dict:
    with get_client() as c:
        r = c.post("/chat/", json={"session_id": session_id, "message": message})
        r.raise_for_status()
        return r.json()


def get_chat_history(session_id: str) -> list:
    with get_client() as c:
        r = c.get(f"/chat/{session_id}/history")
        r.raise_for_status()
        return r.json()


def get_dashboard() -> dict:
    with get_client() as c:
        r = c.get("/metrics/dashboard")
        r.raise_for_status()
        return r.json()


def get_metric_history(limit: int = 100) -> list:
    with get_client() as c:
        r = c.get("/metrics/history", params={"limit": limit})
        r.raise_for_status()
        return r.json()


def post_metric(payload: dict) -> dict:
    with get_client() as c:
        r = c.post("/metrics/", json=payload)
        r.raise_for_status()
        return r.json()


def seed_data(count: int = 60) -> dict:
    with get_client() as c:
        r = c.post("/metrics/seed", params={"count": count})
        r.raise_for_status()
        return r.json()


def get_forecast(metric: str, periods: int = 7) -> dict:
    with get_client() as c:
        r = c.get(f"/metrics/forecast/{metric}", params={"periods": periods})
        r.raise_for_status()
        return r.json()


def get_alerts(limit: int = 50) -> list:
    with get_client() as c:
        r = c.get("/alerts/", params={"limit": limit})
        r.raise_for_status()
        return r.json()


def get_prescriptive() -> list:
    with get_client() as c:
        r = c.get("/alerts/prescriptive")
        r.raise_for_status()
        return r.json()


def health_check() -> bool:
    try:
        with get_client() as c:
            r = c.get("/health", timeout=3.0)
            return r.status_code == 200
    except Exception:
        return False