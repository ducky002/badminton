# Slack Poll Adapter (Scaffold)

This folder is reserved for the Slack implementation:

- Thursday: post poll using Slack Bot token.
- Saturday: collect responses and write canonical JSON consumed by booking manager.

Expected output contract for booking manager:

```json
{
  "people": 7,
  "source": "slack",
  "captured_at": "2026-04-03T08:00:00Z"
}
```

Keep this file as `../booking_manager/data/votes.json` (or pass `--votes-json`).

Quick test command:

```bash
python extract_votes.py --yes 7
```
