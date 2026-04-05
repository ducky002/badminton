from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class Settings:
    booking_base_url: str
    booking_login_url: str
    booking_username: str
    booking_password: str

    timezone: str
    book_day: str
    book_time: str
    cancel_day: str
    cancel_time: str

    total_courts_to_book: int
    players_per_court: int

    login_username_selector: str
    login_password_selector: str
    login_submit_selector: str
    login_preclick_selector: str | None
    badminton_menu_selector: str
    day_view_button_selector: str
    calendar_today_button_selector: str
    calendar_cell_id_prefix: str

    date_picker_selector: str
    apply_date_button_selector: str | None

    free_slot_selector: str
    book_button_within_slot_selector: str | None

    reserved_slot_selector: str
    cancel_button_within_slot_selector: str | None
    cancel_confirm_selector: str | None

    free_slot_text: str | None
    reserved_slot_text: str | None

    headless: bool
    dry_run: bool
    votes_json_path: str

    def validate_login(self) -> None:
        required = {
            "BOOKING_LOGIN_URL": self.booking_login_url,
            "BOOKING_USERNAME": self.booking_username,
            "BOOKING_PASSWORD": self.booking_password,
            "LOGIN_USERNAME_SELECTOR": self.login_username_selector,
            "LOGIN_PASSWORD_SELECTOR": self.login_password_selector,
            "LOGIN_SUBMIT_SELECTOR": self.login_submit_selector,
        }
        self._raise_if_missing(required)

    def validate_booking(self) -> None:
        self.validate_login()
        required = {
            "BOOKING_BASE_URL": self.booking_base_url,
            "DATE_PICKER_SELECTOR": self.date_picker_selector,
            "FREE_SLOT_SELECTOR": self.free_slot_selector,
        }
        self._raise_if_missing(required)

    def validate_day_schedule(self) -> None:
        self.validate_login()
        required = {
            "BOOKING_BASE_URL": self.booking_base_url,
            "BADMINTON_MENU_SELECTOR": self.badminton_menu_selector,
            "DAY_VIEW_BUTTON_SELECTOR": self.day_view_button_selector,
        }
        self._raise_if_missing(required)

    def validate_day_plus_n_schedule(self) -> None:
        self.validate_day_schedule()
        required = {
            "CALENDAR_TODAY_BUTTON_SELECTOR": self.calendar_today_button_selector,
            "CALENDAR_CELL_ID_PREFIX": self.calendar_cell_id_prefix,
        }
        self._raise_if_missing(required)

    def validate_cancellation(self) -> None:
        self.validate_login()
        required = {
            "BOOKING_BASE_URL": self.booking_base_url,
            "DATE_PICKER_SELECTOR": self.date_picker_selector,
            "RESERVED_SLOT_SELECTOR": self.reserved_slot_selector,
        }
        self._raise_if_missing(required)

    @staticmethod
    def _raise_if_missing(required: dict[str, str]) -> None:
        missing = [name for name, value in required.items() if not value]
        if missing:
            joined = ", ".join(missing)
            raise ValueError(f"Missing required environment variables: {joined}")


def _env(name: str, default: str | None = None, required: bool = False) -> str:
    value = os.getenv(name, default)
    if required and not value:
        raise ValueError(f"Missing required environment variable: {name}")
    return value or ""


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name, str(default)).strip().lower()
    return raw in {"1", "true", "yes", "on"}


def from_env() -> Settings:
    return Settings(
        booking_base_url=_env("BOOKING_BASE_URL", ""),
        booking_login_url=_env("BOOKING_LOGIN_URL", ""),
        booking_username=_env("BOOKING_USERNAME", ""),
        booking_password=_env("BOOKING_PASSWORD", ""),
        timezone=_env("TIMEZONE", "Europe/Prague"),
        book_day=_env("BOOK_DAY", "thursday"),
        book_time=_env("BOOK_TIME", "09:00"),
        cancel_day=_env("CANCEL_DAY", "saturday"),
        cancel_time=_env("CANCEL_TIME", "10:00"),
        total_courts_to_book=int(_env("TOTAL_COURTS_TO_BOOK", "4")),
        players_per_court=int(_env("PLAYERS_PER_COURT", "4")),
        login_username_selector=_env("LOGIN_USERNAME_SELECTOR", ""),
        login_password_selector=_env("LOGIN_PASSWORD_SELECTOR", ""),
        login_submit_selector=_env("LOGIN_SUBMIT_SELECTOR", ""),
        login_preclick_selector=_env("LOGIN_PRECLICK_SELECTOR") or None,
        badminton_menu_selector=_env("BADMINTON_MENU_SELECTOR", "#HeaderPanel_MyMenu_DXI2_T"),
        day_view_button_selector=_env("DAY_VIEW_BUTTON_SELECTOR", "#LeftPanel_LeftPanelContent_RadioButtonsGroupBox_ASPxButton3_I"),
        calendar_today_button_selector=_env("CALENDAR_TODAY_BUTTON_SELECTOR", "#ctl00_LeftPanel_LeftPanelContent_DateNavigator_cal_BT"),
        calendar_cell_id_prefix=_env("CALENDAR_CELL_ID_PREFIX", "ctl00_LeftPanel_LeftPanelContent_DateNavigator_cal_mc_"),
        date_picker_selector=_env("DATE_PICKER_SELECTOR", ""),
        apply_date_button_selector=_env("APPLY_DATE_BUTTON_SELECTOR") or None,
        free_slot_selector=_env("FREE_SLOT_SELECTOR", ""),
        book_button_within_slot_selector=_env("BOOK_BUTTON_WITHIN_SLOT_SELECTOR") or None,
        reserved_slot_selector=_env("RESERVED_SLOT_SELECTOR", ""),
        cancel_button_within_slot_selector=_env("CANCEL_BUTTON_WITHIN_SLOT_SELECTOR") or None,
        cancel_confirm_selector=_env("CANCEL_CONFIRM_SELECTOR") or None,
        free_slot_text=_env("FREE_SLOT_TEXT") or None,
        reserved_slot_text=_env("RESERVED_SLOT_TEXT") or None,
        headless=_env_bool("HEADLESS", True),
        dry_run=_env_bool("DRY_RUN", False),
        votes_json_path=_env("VOTES_JSON_PATH", "./data/votes.json"),
    )
