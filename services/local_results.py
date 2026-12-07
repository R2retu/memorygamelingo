"""Save game results locally on the device.

The "Save with email" button on the results screen only stores the email
together with the result on this device (Flet client_storage). It never
sends any email — there is no backend.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

KEY = "smart_choices_results"

# In-memory fallback if client_storage is unavailable.
_MEMORY: list[dict] = []


def save_result(page, email: str, human_score: int, robokob_score: int, winner: str) -> bool:
    entry = {
        "email": email,
        "human_score": human_score,
        "robokob_score": robokob_score,
        "winner": winner,
        "saved_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        raw = page.client_storage.get(KEY)
        items = json.loads(raw) if raw else []
        if not isinstance(items, list):
            items = []
    except Exception:
        items = list(_MEMORY)
    items.append(entry)
    try:
        page.client_storage.set(KEY, json.dumps(items))
    except Exception:
        _MEMORY.append(entry)
    return True
