from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class VoteSnapshot:
    people: int
    source: str = "unknown"
    captured_at: str | None = None


def load_votes(votes_json_path: str) -> VoteSnapshot:
    path = Path(votes_json_path)
    if not path.exists():
        raise FileNotFoundError(f"Votes JSON not found: {path}")

    with path.open("r", encoding="utf-8") as f:
        payload = json.load(f)

    if "people" in payload:
        people = int(payload["people"])
    elif "yes" in payload:
        people = int(payload["yes"])
    else:
        raise ValueError("Votes JSON must include either 'people' or 'yes'.")

    return VoteSnapshot(
        people=max(0, people),
        source=str(payload.get("source", "unknown")),
        captured_at=payload.get("captured_at"),
    )
