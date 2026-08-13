"""
Lightweight JSON-file persistence for submitted requests in the demo app.

A real deployment would use a proper database; this demo uses a flat JSON
file so the project has zero external infra to set up and works immediately
after `streamlit run app.py` or on Streamlit Community Cloud.
"""

import json
from datetime import datetime
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "requests.json"


def _ensure_file():
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not DATA_PATH.exists():
        DATA_PATH.write_text("[]")


def load_requests() -> list[dict]:
    _ensure_file()
    try:
        return json.loads(DATA_PATH.read_text())
    except json.JSONDecodeError:
        return []


def save_requests(requests: list[dict]) -> None:
    _ensure_file()
    DATA_PATH.write_text(json.dumps(requests, indent=2, default=str))


def add_request(record: dict) -> None:
    requests = load_requests()
    record["request_id"] = f"REQ-{len(requests) + 1:04d}"
    record["submitted_at"] = datetime.now().isoformat(timespec="seconds")
    record["status"] = "Pending Review"
    record["reviewer_notes"] = ""
    record["decided_at"] = None
    requests.append(record)
    save_requests(requests)


def update_request_status(request_id: str, status: str, notes: str = "") -> None:
    requests = load_requests()
    for r in requests:
        if r["request_id"] == request_id:
            r["status"] = status
            r["reviewer_notes"] = notes
            r["decided_at"] = datetime.now().isoformat(timespec="seconds")
            break
    save_requests(requests)


TIER_PRIORITY = {"Tier 0 — Mandatory Full Review": 0, "High": 1, "Medium": 2, "Low": 3}


def queue_sorted(requests: list[dict]) -> list[dict]:
    return sorted(requests, key=lambda r: (TIER_PRIORITY.get(r.get("tier"), 9), r.get("submitted_at", "")))
