from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Normalize WhatsApp poll data to booking-manager votes JSON")
    p.add_argument("--yes", type=int, required=True, help="Total YES votes")
    p.add_argument("--out", type=str, default="../booking_manager/data/votes.json", help="Output JSON path")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "people": max(0, args.yes),
        "source": "whatsapp",
        "captured_at": datetime.now(timezone.utc).isoformat(),
    }
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Wrote votes JSON to: {out_path}")


if __name__ == "__main__":
    main()
