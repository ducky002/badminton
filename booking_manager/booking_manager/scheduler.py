from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo


DAY_TO_INDEX = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}


@dataclass
class WeeklySchedule:
    book_day: str
    book_time: str
    cancel_day: str
    cancel_time: str
    timezone: str


class LoopScheduler:
    def __init__(self, schedule: WeeklySchedule):
        self.schedule = schedule
        self._last_book_run_date: date | None = None
        self._last_cancel_run_date: date | None = None

    def run_forever(self, on_book, on_cancel) -> None:
        tz = ZoneInfo(self.schedule.timezone)
        while True:
            now = datetime.now(tz)
            run_date = now.date()

            if self._should_run(now, self.schedule.book_day, self.schedule.book_time):
                if self._last_book_run_date != run_date:
                    on_book()
                    self._last_book_run_date = run_date

            if self._should_run(now, self.schedule.cancel_day, self.schedule.cancel_time):
                if self._last_cancel_run_date != run_date:
                    on_cancel()
                    self._last_cancel_run_date = run_date

            time.sleep(20)

    @staticmethod
    def next_weekday(from_date: date, target_day_name: str) -> date:
        target_idx = DAY_TO_INDEX[target_day_name.lower()]
        delta = (target_idx - from_date.weekday()) % 7
        return from_date + timedelta(days=delta)

    @staticmethod
    def next_sunday(from_date: date) -> date:
        delta = (6 - from_date.weekday()) % 7
        return from_date + timedelta(days=delta)

    @staticmethod
    def _should_run(now: datetime, day_name: str, hhmm: str) -> bool:
        day_ok = now.weekday() == DAY_TO_INDEX[day_name.lower()]
        hour, minute = [int(x) for x in hhmm.split(":", maxsplit=1)]
        time_ok = now.hour == hour and now.minute == minute
        return day_ok and time_ok
