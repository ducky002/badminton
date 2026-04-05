from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

from booking_manager.booking_site import BookingSiteClient
from booking_manager.config import from_env
from booking_manager.decision import compute_courts_needed, compute_courts_to_cancel
from booking_manager.scheduler import LoopScheduler, WeeklySchedule
from booking_manager.votes import load_votes


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Badminton booking manager")
    parser.add_argument("--loginnow", action="store_true", default=False, help="Test login immediately")
    parser.add_argument("--dayschedulenow", action="store_true", default=False, help="Open day schedule immediately")
    parser.add_argument("--dayplusnow", action="store_true", default=False, help="Open day+N schedule immediately")
    parser.add_argument("--day-offset", type=int, default=3, help="Day offset for --dayplusnow (default: 3)")
    parser.add_argument("--booknow", action="store_true", default=False, help="Book immediately")
    parser.add_argument("--cancelnow", action="store_true", default=False, help="Cancel immediately")
    parser.add_argument(
        "--target-date",
        type=str,
        default="",
        help="Target booking date (YYYY-MM-DD). Defaults to next Sunday in configured timezone.",
    )
    parser.add_argument(
        "--votes-json",
        type=str,
        default="",
        help="Path to votes JSON. Overrides VOTES_JSON_PATH from env.",
    )
    return parser.parse_args()


def resolve_target_date(raw_target_date: str, timezone: str):
    if raw_target_date:
        return datetime.strptime(raw_target_date, "%Y-%m-%d").date()
    tz = ZoneInfo(timezone)
    today = datetime.now(tz).date()
    return LoopScheduler.next_sunday(today)


def main() -> None:
    load_dotenv()
    args = parse_args()
    settings = from_env()

    votes_json = args.votes_json or settings.votes_json_path
    target_date = resolve_target_date(args.target_date, settings.timezone)

    client = BookingSiteClient(settings)

    def do_book() -> None:
        res = client.book_first_n_free_courts(target_date=target_date, n=settings.total_courts_to_book)
        print(
            f"BOOK requested={res.requested} completed={res.completed} target_date={target_date.isoformat()} dry_run={settings.dry_run}"
        )

    def do_login() -> None:
        result = client.test_login()
        print(f"LOGIN success={result.success} url={result.current_url} message='{result.message}'")
        if not result.success:
            raise SystemExit(1)

    def do_day_schedule() -> None:
        result = client.get_day_schedule()
        print(f"DAY_SCHEDULE success={result.success} url={result.current_url} message='{result.message}'")
        if not result.success:
            raise SystemExit(1)

    def do_day_plus_n_schedule() -> None:
        result = client.get_day_plus_n_schedule(args.day_offset)
        print(f"DAY_PLUS_N success={result.success} url={result.current_url} message='{result.message}'")
        if not result.success:
            raise SystemExit(1)

    def do_cancel() -> None:
        votes = load_votes(votes_json)
        courts_needed = compute_courts_needed(votes.people, players_per_court=settings.players_per_court)
        courts_to_cancel = compute_courts_to_cancel(settings.total_courts_to_book, courts_needed)
        res = client.cancel_n_reserved_courts(target_date=target_date, n=courts_to_cancel)
        print(
            "CANCEL "
            f"people={votes.people} courts_needed={courts_needed} to_cancel={courts_to_cancel} "
            f"requested={res.requested} completed={res.completed} source={votes.source} "
            f"target_date={target_date.isoformat()} dry_run={settings.dry_run}"
        )

    if args.loginnow:
        do_login()

    if args.dayschedulenow:
        do_day_schedule()

    if args.dayplusnow:
        do_day_plus_n_schedule()

    if args.booknow:
        do_book()

    if args.cancelnow:
        do_cancel()

    if not args.loginnow and not args.dayschedulenow and not args.dayplusnow and not args.booknow and not args.cancelnow:
        schedule = WeeklySchedule(
            book_day=settings.book_day,
            book_time=settings.book_time,
            cancel_day=settings.cancel_day,
            cancel_time=settings.cancel_time,
            timezone=settings.timezone,
        )
        print(
            "Scheduler running with "
            f"book={schedule.book_day}@{schedule.book_time} "
            f"cancel={schedule.cancel_day}@{schedule.cancel_time} "
            f"tz={schedule.timezone}"
        )
        LoopScheduler(schedule).run_forever(on_book=do_book, on_cancel=do_cancel)


if __name__ == "__main__":
    Path("./data").mkdir(parents=True, exist_ok=True)
    main()
