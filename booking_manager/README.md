# Booking Manager Bot

Automates badminton court booking and cancellation.

## What this bot does

- Thursday at configured time: logs in and books first 4 available courts.
- Saturday at configured time: reads votes JSON, computes needed courts, and cancels extras.
- Testing helpers:
  - `--booknow` books immediately.
  - `--cancelnow` cancels immediately.

## Setup

1. Install dependencies:

```bash
cd booking_manager
pip install -r requirements.txt
python -m playwright install chromium
```

If Chromium complains about missing Linux libraries on Ubuntu or Debian, run:

```bash
./scripts/install_playwright_deps_ubuntu.sh
```

Or manually:

```bash
sudo apt-get update
sudo apt-get install -y \
  libatk1.0-0 \
  libatk-bridge2.0-0 \
  libatspi2.0-0 \
  libxdamage1 \
  libgbm1
python -m playwright install chromium
```

2. Configure environment:

```bash
cp .env.example .env
```

3. Fill all required selector and credential values in `.env`.

## Run modes

1. Test login immediately:

```bash
python run.py --loginnow
```

1. Open day schedule flow immediately (login -> BADMINTON -> Day):

```bash
python run.py --dayschedulenow
```

1. Open day+N schedule flow immediately (default N=3):

```bash
python run.py --dayplusnow
```

Override offset:

```bash
python run.py --dayplusnow --day-offset 3
```

1. Run scheduler (default):

```bash
python run.py
```

2. Book immediately:

```bash
python run.py --booknow
```

3. Cancel immediately (reads votes JSON):

```bash
python run.py --cancelnow
```

4. Override target date for tests:

```bash
python run.py --booknow --target-date 2026-04-05
```

5. Override votes file:

```bash
python run.py --cancelnow --votes-json ./data/votes.json
```

## Votes JSON contract

Provide either `people` or `yes`:

```json
{
  "people": 7,
  "source": "whatsapp",
  "captured_at": "2026-04-03T08:00:00Z"
}
```

## Computation

- `courts_needed = ceil(people / 4)`
- `courts_to_cancel = max(total_booked - courts_needed, 0)`

Example: `people=7`, `total_booked=4` -> needed `2`, cancel `2`.

## Important

This implementation is selector-driven by `.env` because the booking site has no documented public API. Use the selector checklist in `SELECTOR_REQUIREMENTS.md`.

Credentials for local testing should be stored in `.env` (`BOOKING_USERNAME`, `BOOKING_PASSWORD`).

You do not need to add Playwright to shell environment variables. If it is installed in the active Python environment, use `python -m playwright ...`.
