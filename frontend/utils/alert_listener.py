import threading
import json
import requests
import os
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

_thread: threading.Thread | None = None
_alert_queue: list = []
_lock = threading.Lock()


def _listen():
    url = f"{BASE_URL}/alerts/stream"
    try:
        with requests.get(url, stream=True, timeout=None) as resp:
            for line in resp.iter_lines():
                if line and line.startswith(b"data:"):
                    raw = line[5:].strip()
                    if raw:
                        try:
                            alert = json.loads(raw)
                            with _lock:
                                _alert_queue.append(alert)
                        except json.JSONDecodeError:
                            pass
    except Exception:
        pass


def start_listener():
    global _thread
    if _thread is None or not _thread.is_alive():
        _thread = threading.Thread(target=_listen, daemon=True)
        _thread.start()


def drain_alerts() -> list:
    with _lock:
        alerts = list(_alert_queue)
        _alert_queue.clear()
    return alerts