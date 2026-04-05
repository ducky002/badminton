# WhatsApp Poll Adapter (Scaffold)

This folder is reserved for WhatsApp poll ingestion (webhook/3rd-party API).

Flow:

- Thursday: create poll in group.
- Saturday cutoff: fetch final poll count and write canonical JSON.

Expected output contract for booking manager:

```json
{
  "people": 7,
  "source": "whatsapp",
  "captured_at": "2026-04-03T08:00:00Z"
}
```

Write to `../booking_manager/data/votes.json` (or pass `--votes-json`).

Quick test command:

```bash
python extract_votes.py --yes 7
```
