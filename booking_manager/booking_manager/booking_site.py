from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from datetime import date

from playwright.sync_api import Error, Page, TimeoutError as PlaywrightTimeoutError, sync_playwright

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv() -> bool:
        return False

try:
    from .config import Settings, from_env
except ImportError:
    from config import Settings, from_env

try:
    from .cell_calculator import BookingCells, calculate_cells
except ImportError:
    from cell_calculator import BookingCells, calculate_cells


@dataclass
class ActionResult:
    requested: int
    completed: int


@dataclass
class LoginResult:
    success: bool
    current_url: str
    message: str


@dataclass
class DayScheduleResult:
    success: bool
    current_url: str
    message: str


@dataclass
class DayPlusNResult:
    success: bool
    current_url: str
    message: str


@dataclass
class ClickBlockResult:
    success: bool
    current_url: str
    message: str


@dataclass
class BookCourtResult:
    success: bool
    courts_booked: list
    court_status: dict
    message: str


class BookingSiteClient:
    def __init__(self, settings: Settings):
        self.settings = settings

    def _wait_after_action(self, page: Page, label: str, ms: int = 700) -> None:
        print(f"[WAIT] {label}: {ms}ms")
        page.wait_for_timeout(ms)

    def test_login(self) -> LoginResult:
        self.settings.validate_login()
        print("[TEST_LOGIN] Starting login test...")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.settings.headless)
            page = browser.new_page()
            try:
                self._login(page)
                
                lower_url = page.url.lower()
                print(f"[TEST_LOGIN] URL check: {page.url}")
                looks_like_login_page = "signin.aspx" in lower_url or "login.aspx" in lower_url
                print(f"[TEST_LOGIN] Looks like login page: {looks_like_login_page}")
                
                try:
                    username_still_visible = page.locator(self.settings.login_username_selector).first.is_visible(timeout=1500)
                    print(f"[TEST_LOGIN] Username field still visible: {username_still_visible}")
                except (PlaywrightTimeoutError, Error) as e:
                    print(f"[TEST_LOGIN] Could not check username visibility: {e}")
                    username_still_visible = False

                success = not (looks_like_login_page and username_still_visible)
                message = "Login successful" if success else "Still on login page after submit"
                print(f"[TEST_LOGIN] Final result: success={success}, message='{message}'")
                return LoginResult(success=success, current_url=page.url, message=message)
            except Exception as e:
                print(f"[TEST_LOGIN] ERROR during login: {e}")
                raise
            finally:
                browser.close()

    def get_day_schedule(self) -> DayScheduleResult:
        self.settings.validate_day_schedule()
        print("[DAY_SCHEDULE] Starting day schedule flow...")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.settings.headless)
            page = browser.new_page()
            try:
                self._login(page)

                print(f"[DAY_SCHEDULE] Navigating to scheduler page: {self.settings.booking_base_url}")
                page.goto(self.settings.booking_base_url, wait_until="domcontentloaded")
                page.wait_for_load_state("networkidle")
                print(f"[DAY_SCHEDULE] Scheduler loaded, URL: {page.url}")

                print(f"[DAY_SCHEDULE] Clicking BADMINTON menu: {self.settings.badminton_menu_selector}")
                page.evaluate("selector => document.querySelector(selector).click()", self.settings.badminton_menu_selector)
                print("[DAY_SCHEDULE] BADMINTON clicked ✓")

                print("[DAY_SCHEDULE] Waiting for page to settle after BADMINTON click...")
                page.wait_for_load_state("domcontentloaded")
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(400)
                print(f"[DAY_SCHEDULE] After BADMINTON click URL: {page.url}")

                print(f"[DAY_SCHEDULE] Clicking Day button (container div)")

                with page.expect_navigation():
                    page.locator("#LeftPanel_LeftPanelContent_RadioButtonsGroupBox_ASPxButton3_CD").click()

                print("[DAY_SCHEDULE] Day clicked ✓")

                page.wait_for_load_state("networkidle")
                print(f"[DAY_SCHEDULE] Final URL: {page.url}")
                print("[DAY_SCHEDULE] Flow completed ✓")
                return DayScheduleResult(success=True, current_url=page.url, message="Day schedule opened")
            except Exception as e:
                print(f"[DAY_SCHEDULE] ERROR: {e}")
                return DayScheduleResult(success=False, current_url=page.url, message=str(e))
            finally:
                browser.close()

    def get_day_plus_n_schedule(self, n: int = 3) -> DayPlusNResult:
        self.settings.validate_day_plus_n_schedule()
        print(f"[DAY_PLUS_N] Starting day+{n} schedule flow...")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.settings.headless)
            page = browser.new_page()
            try:
                self._login(page)

                print(f"[DAY_PLUS_N] Navigating to scheduler page: {self.settings.booking_base_url}")
                page.goto(self.settings.booking_base_url, wait_until="domcontentloaded")
                page.wait_for_load_state("networkidle")
                print(f"[DAY_PLUS_N] Scheduler loaded, URL: {page.url}")

                print(f"[DAY_PLUS_N] Clicking BADMINTON menu: {self.settings.badminton_menu_selector}")
                page.evaluate("selector => document.querySelector(selector).click()", self.settings.badminton_menu_selector)
                print("[DAY_PLUS_N] BADMINTON clicked ✓")

                print("[DAY_PLUS_N] Waiting for page to settle after BADMINTON click...")
                page.wait_for_load_state("domcontentloaded")
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(400)
                print(f"[DAY_PLUS_N] After BADMINTON click URL: {page.url}")

                print("[DAY_PLUS_N] Clicking Day button")
                with page.expect_navigation():
                    page.locator("#LeftPanel_LeftPanelContent_RadioButtonsGroupBox_ASPxButton3_CD").click()
                page.wait_for_load_state("networkidle")
                print("[DAY_PLUS_N] Day clicked ✓")

                print(f"[DAY_PLUS_N] Clicking Today button: {self.settings.calendar_today_button_selector}")
                page.evaluate("selector => document.querySelector(selector).click()", self.settings.calendar_today_button_selector)
                page.wait_for_timeout(800)
                print("[DAY_PLUS_N] Today clicked ✓")

                print(f"[DAY_PLUS_N] Resolving today index and dispatch-clicking day+{n}...")
                result = page.evaluate(
                    """
                    ({ prefix, offset }) => {
                      const selected =
                    document.querySelector('td.dxeCalendarDay_Office365.dxeCalendarToday_Office365.dxeCalendarSelected_Office365') ||
                    document.querySelector('td.dxeCalendarDay_Office365.dxeCalendarToday_Office365') ||
                    document.querySelector('td.dxeCalendarDay_Office365.dxeCalendarSelected_Office365');

                    if (!selected) {
                    return { ok: false, error: 'today/selected day cell not found' };
                    }

                      const todayIndex = parseInt(selected.id.split('_').pop(), 10);
                      const targetIndex = todayIndex + offset;
                      const targetId = `${prefix}${targetIndex}`;
                      const el = document.getElementById(targetId);
                      if (!el) {
                        return { ok: false, error: `target day cell not found: ${targetId}`, todayIndex, targetIndex };
                      }

                      el.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }));
                      setTimeout(() => el.dispatchEvent(new MouseEvent('mouseup', { bubbles: true })), 50);

                      return { ok: true, todayIndex, targetIndex, targetId };
                    }
                    """,
                    {"prefix": self.settings.calendar_cell_id_prefix, "offset": n},
                )

                if not result.get("ok"):
                    message = result.get("error", "unknown calendar selection error")
                    print(f"[DAY_PLUS_N] ERROR: {message}")
                    return DayPlusNResult(success=False, current_url=page.url, message=message)

                print(
                    "[DAY_PLUS_N] Calendar selection done "
                    f"todayIndex={result.get('todayIndex')} targetIndex={result.get('targetIndex')} "
                    f"targetId={result.get('targetId')}"
                )
                page.wait_for_timeout(700)
                page.wait_for_load_state("networkidle")
                print(f"[DAY_PLUS_N] Final URL: {page.url}")
                print("[DAY_PLUS_N] Flow completed ✓")
                return DayPlusNResult(success=True, current_url=page.url, message="Day+N schedule opened")
            except Exception as e:
                print(f"[DAY_PLUS_N] ERROR: {e}")
                return DayPlusNResult(success=False, current_url=page.url, message=str(e))
            finally:
                browser.close()

    def click_time_block(self, block_id: str = "1_7", day_offset: int = 3) -> ClickBlockResult:
        """Full flow: login -> BADMINTON -> Day -> select day+N -> click single time cell.

        block_id is the suffix after 'DXCntv0_', e.g. '1_7' means column 1 row 7.
        """
        self.settings.validate_day_plus_n_schedule()
        full_id = f"ctl00_PageContent_Scheduler_containerBlock_DXCntv{block_id}"
        print(f"[CLICK_BLOCK] block_id='{block_id}' full_id='{full_id}' day_offset={day_offset}")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.settings.headless)
            page = browser.new_page()
            try:
                self._login(page)

                print(f"[CLICK_BLOCK] Navigating to scheduler: {self.settings.booking_base_url}")
                page.goto(self.settings.booking_base_url, wait_until="domcontentloaded")
                page.wait_for_load_state("networkidle")
                print(f"[CLICK_BLOCK] Scheduler loaded ✓  URL: {page.url}")

                print(f"[CLICK_BLOCK] Clicking BADMINTON menu")
                page.evaluate("selector => document.querySelector(selector).click()", self.settings.badminton_menu_selector)
                page.wait_for_load_state("domcontentloaded")
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(400)
                print("[CLICK_BLOCK] BADMINTON clicked ✓")

                print("[CLICK_BLOCK] Clicking Day button")
                with page.expect_navigation():
                    page.locator("#LeftPanel_LeftPanelContent_RadioButtonsGroupBox_ASPxButton3_CD").click()
                page.wait_for_load_state("networkidle")
                print("[CLICK_BLOCK] Day view active ✓")

                print(f"[CLICK_BLOCK] Clicking Today: {self.settings.calendar_today_button_selector}")
                page.evaluate("selector => document.querySelector(selector).click()", self.settings.calendar_today_button_selector)
                page.wait_for_timeout(400)
                print("[CLICK_BLOCK] Today clicked ✓")

                print(f"[CLICK_BLOCK] Selecting day+{day_offset} via mousedown/mouseup...")
                # Give calendar AJAX callback time to render selected cell
                page.wait_for_timeout(600)
                cal = page.evaluate(
                    """
                    ({ prefix, offset }) => {
                      // Find the selected cell that specifically belongs to the date navigator grid
                      const allSelected = document.querySelectorAll('td.dxeCalendarSelected_Office365');
                      let sel = null;
                      for (const el of allSelected) {
                        if (el.id && el.id.includes('_cal_mc_')) { sel = el; break; }
                      }
                      if (!sel) return { ok: false, error: 'cal_mc selected cell not found', foundIds: Array.from(allSelected).map(e => e.id) };
                      const rawSuffix = sel.id.split('_').pop();
                      const todayIdx = parseInt(rawSuffix, 10);
                      if (isNaN(todayIdx)) return { ok: false, error: `could not parse index from id: ${sel.id}`, rawSuffix };
                      const targetIdx = todayIdx + offset;
                      const targetId = `${prefix}${targetIdx}`;
                      const target = document.getElementById(targetId);
                      if (!target) return { ok: false, error: `target cell not found: ${targetId}`, todayIdx, targetIdx };
                      target.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }));
                      setTimeout(() => target.dispatchEvent(new MouseEvent('mouseup', { bubbles: true })), 50);
                      return { ok: true, todayIdx, targetIdx, targetId };
                    }
                    """,
                    {"prefix": self.settings.calendar_cell_id_prefix, "offset": day_offset},
                )
                if not cal.get("ok"):
                    msg = cal.get("error", "calendar selection failed")
                    print(f"[CLICK_BLOCK] ERROR date selection: {msg}")
                    return ClickBlockResult(success=False, current_url=page.url, message=msg)
                print(f"[CLICK_BLOCK] Date selected ✓  todayIdx={cal.get('todayIdx')} targetIdx={cal.get('targetIdx')} targetId={cal.get('targetId')}")

                page.wait_for_timeout(700)
                page.wait_for_load_state("networkidle")

                print(f"[CLICK_BLOCK] Clicking time cell: #{full_id}")
                clicked = page.evaluate(
                    """
                    (id) => {
                      const el = document.getElementById(id);
                      if (!el) return { ok: false, error: `cell not found: ${id}` };
                      el.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }));
                      setTimeout(() => el.dispatchEvent(new MouseEvent('mouseup', { bubbles: true })), 50);
                      return { ok: true };
                    }
                    """,
                    full_id,
                )
                if not clicked.get("ok"):
                    msg = clicked.get("error", "cell click failed")
                    print(f"[CLICK_BLOCK] ERROR clicking cell: {msg}")
                    return ClickBlockResult(success=False, current_url=page.url, message=msg)

                print("[CLICK_BLOCK] Time cell clicked ✓  Waiting for popup...")
                page.wait_for_timeout(1000)
                page.wait_for_load_state("networkidle")
                print(f"[CLICK_BLOCK] Final URL: {page.url}")
                print("[CLICK_BLOCK] Flow completed ✓ (popup should be open)")
                return ClickBlockResult(success=True, current_url=page.url, message="Time cell clicked, popup should be open")
            except Exception as e:
                print(f"[CLICK_BLOCK] ERROR: {e}")
                return ClickBlockResult(success=False, current_url=page.url, message=str(e))
            finally:
                browser.close()

    def book_court_by_time(
        self,
        start_time: str,
        duration: float,
        courts: list,
        day_offset: int = 3,
    ) -> BookCourtResult:
        """
        Navigate to day+N, check slot availability per court, click first cell, fill end time.

        For each court:
          i = court - 1
          j = (hour - 7)*2 + minute//30   (7:00 = row 0, each 30 min = +1)
          Checks cells i_j .. i_{j + d_slots - 1}.
          If all cells present  → clicks i_j → waits for popup → sets end time field.
          If any cell missing   → prints "Slot not available" and tries next court.

        start_time : 'H:M' string, e.g. '10:30'
        duration   : hours as float, e.g. 2.0 or 1.5
        courts     : list of 1-indexed court numbers, e.g. [1, 2]
        """
        self.settings.validate_day_plus_n_schedule()

        bookings = calculate_cells(start_time, duration, courts)

        print(
            f"[BOOK_COURT] start={start_time}  duration={duration}h  "
            f"courts={courts}  day_offset={day_offset}"
        )
        for bc in bookings:
            print(
                f"[BOOK_COURT]   Court {bc.court}: i={bc.i} j={bc.j} "
                f"cells={bc.cell_ids}  end_time={bc.end_time_str}"
            )

        # DevExpress popup identifiers
        POPUP_SAVE_BUTTON_ID = (
            "ctl00_PageContent_Scheduler_formBlock_AptFrmContainer_"
            "AppointmentForm_CallbackPanel_MainFormLayout_Save_I"
        )
        SCHEDULER_CELL_PREFIX = "ctl00_PageContent_Scheduler_containerBlock_DXCntv"

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.settings.headless)
            page = browser.new_page()
            try:
                self._login(page)

                print(f"[BOOK_COURT] Navigating to scheduler: {self.settings.booking_base_url}")
                page.goto(self.settings.booking_base_url, wait_until="domcontentloaded")
                page.wait_for_load_state("networkidle")
                print(f"[BOOK_COURT] Scheduler loaded ✓  URL: {page.url}")

                print("[BOOK_COURT] Clicking BADMINTON menu")
                page.evaluate(
                    "selector => document.querySelector(selector).click()",
                    self.settings.badminton_menu_selector,
                )
                self._wait_after_action(page, "after BADMINTON click")
                page.wait_for_load_state("domcontentloaded")
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(400)
                print("[BOOK_COURT] BADMINTON clicked ✓")

                print("[BOOK_COURT] Clicking Day button")
                with page.expect_navigation():
                    page.locator(
                        "#LeftPanel_LeftPanelContent_RadioButtonsGroupBox_ASPxButton3_CD"
                    ).click()
                self._wait_after_action(page, "after Day button click")
                page.wait_for_load_state("networkidle")
                print("[BOOK_COURT] Day view active ✓")

                print(f"[BOOK_COURT] Clicking Today: {self.settings.calendar_today_button_selector}")
                page.evaluate(
                    "selector => document.querySelector(selector).click()",
                    self.settings.calendar_today_button_selector,
                )
                self._wait_after_action(page, "after Today click")
                page.wait_for_timeout(600)
                print("[BOOK_COURT] Today clicked ✓")

                print(f"[BOOK_COURT] Selecting day+{day_offset} via calendar dispatch...")
                cal = page.evaluate(
                    """
                    ({ prefix, offset }) => {
                                            const selected =
                                                document.querySelector('td.dxeCalendarDay_Office365.dxeCalendarToday_Office365.dxeCalendarSelected_Office365') ||
                                                document.querySelector('td.dxeCalendarDay_Office365.dxeCalendarToday_Office365') ||
                                                document.querySelector('td.dxeCalendarDay_Office365.dxeCalendarSelected_Office365');

                                            let sel = selected;
                                            if (!sel || !sel.id || !sel.id.includes('_cal_mc_')) {
                                                const allSelected = document.querySelectorAll('td.dxeCalendarSelected_Office365');
                                                for (const el of allSelected) {
                                                    if (el.id && el.id.includes('_cal_mc_')) {
                                                        sel = el;
                                                        break;
                                                    }
                                                }
                                            }

                                            if (!sel) {
                                                return {
                                                    ok: false,
                                                    error: 'today/selected calendar day cell not found',
                                                };
                                            }

                                            const todayIdx = parseInt(sel.id.split('_').pop(), 10);
                                            if (isNaN(todayIdx)) {
                                                return { ok: false, error: 'could not parse today index from: ' + sel.id };
                                            }
                      const targetIdx = todayIdx + offset;
                      const targetId = prefix + targetIdx;
                      const target = document.getElementById(targetId);
                      if (!target) return { ok: false, error: 'target date cell not found: ' + targetId };
                      target.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }));
                      setTimeout(() => target.dispatchEvent(new MouseEvent('mouseup', { bubbles: true })), 50);
                      return { ok: true, todayIdx, targetIdx, targetId };
                    }
                    """,
                    {"prefix": self.settings.calendar_cell_id_prefix, "offset": day_offset},
                )
                if not cal.get("ok"):
                    msg = cal.get("error", "calendar selection failed")
                    print(f"[BOOK_COURT] ERROR date selection: {msg}")
                    return BookCourtResult(success=False, courts_booked=[], court_status={}, message=msg)

                print(
                    f"[BOOK_COURT] Date selected ✓  "
                    f"todayIdx={cal.get('todayIdx')} targetId={cal.get('targetId')}"
                )
                self._wait_after_action(page, "after date selection")
                page.wait_for_timeout(700)
                page.wait_for_load_state("networkidle")

                courts_booked: list = []
                court_status: dict = {}

                for bc in bookings:
                    print(
                        f"[BOOK_COURT] Court {bc.court}: "
                        f"checking {bc.d_slots} cells {bc.cell_ids} ..."
                    )

                    # Check all slots exist in the scheduler grid
                    avail = page.evaluate(
                        """
                        ({ prefix, cellIds }) => {
                          const missing = cellIds.filter(id => !document.getElementById(prefix + id));
                          return { available: missing.length === 0, missing };
                        }
                        """,
                        {"prefix": SCHEDULER_CELL_PREFIX, "cellIds": bc.cell_ids},
                    )

                    if not avail.get("available"):
                        missing = avail.get("missing", [])
                        court_status[bc.court] = False
                        print(
                            f"[BOOK_COURT] Slot not available: court {bc.court} "
                            f"start={start_time} duration={duration}h  "
                            f"missing cells: {missing}"
                        )
                        continue

                    print(f"[BOOK_COURT] Court {bc.court}: all cells available ✓")

                    # Click the first cell (opens the booking popup)
                    # Sequence tested in browser console: mousedown, mouseup, click,
                    # mousedown, mouseup, click, dblclick — this is what reliably
                    # triggers the DevExpress scheduler to open the appointment form.
                    full_first_id = SCHEDULER_CELL_PREFIX + bc.first_cell
                    print(f"[BOOK_COURT] Clicking first cell: #{full_first_id}")
                    full_first_id = SCHEDULER_CELL_PREFIX + bc.first_cell
                    print(f"[BOOK_COURT] Clicking first cell with real mouse dblclick: #{full_first_id}")

                    try:
                        cell_locator = page.locator(f"#{full_first_id}")
                        cell_locator.wait_for(state="visible", timeout=5000)
                        cell_locator.scroll_into_view_if_needed()

                        box = cell_locator.bounding_box()
                        if box is None:
                            raise Exception("No bounding box for cell")

                        x = box["x"] + box["width"] / 2
                        y = box["y"] + box["height"] / 2

                        page.mouse.move(x, y)
                        self._wait_after_action(page, "after mouse move to cell", 250)
                        page.mouse.dblclick(x, y, delay=80)
                        self._wait_after_action(page, "after cell double click", 1200)

                    except (PlaywrightTimeoutError, Error, Exception) as e:
                        court_status[bc.court] = False
                        print(f"[BOOK_COURT] ERROR clicking {full_first_id}: {e}")
                        continue

                    print("[BOOK_COURT] Cell double-clicked ✓  waiting for popup form to load...")
                    # Wait for the save/OK button to become visible — this is the
                    # definitive signal that the CallbackPanel AJAX has finished and
                    # all form fields (including the time combobox) exist in the DOM.
                    save_locator = page.locator(f"#{POPUP_SAVE_BUTTON_ID}")
                    try:
                        save_locator.wait_for(state="visible", timeout=8000)
                        print("[BOOK_COURT] Popup form loaded (save button visible) ✓")
                    except (PlaywrightTimeoutError, Error) as e:
                        court_status[bc.court] = False
                        print(f"[BOOK_COURT] ERROR: popup did not load for court {bc.court}: {e}")
                        continue

                    # Set end time using the exact approach verified in browser console:
                    # set .value, fire 'input', 'change', then blur(), and also update
                    # the DevExpress hidden value field.
                    print(
                        f"[BOOK_COURT] Setting end time: "
                        f"text='{bc.end_time_str}'  hidden={bc.end_time_hidden}"
                    )
                    time_result = page.evaluate(
                        """
                        ({ timeStr, timeValue }) => {
                          const i = document.querySelector('input[id$="AppointmentCasDo_I"]');
                          if (!i) return { ok: false, error: 'time input not found' };
                          i.value = timeStr;
                          i.dispatchEvent(new Event('input',  { bubbles: true }));
                          i.dispatchEvent(new Event('change', { bubbles: true }));
                          i.blur();
                          const h = document.querySelector('input[id$="AppointmentCasDo_VI"]');
                          if (h) h.value = String(timeValue);
                          return { ok: true };
                        }
                        """,
                        {"timeStr": bc.end_time_str, "timeValue": bc.end_time_hidden},
                    )

                    if not time_result.get("ok"):
                        court_status[bc.court] = False
                        print(
                            f"[BOOK_COURT] ERROR setting end time for court {bc.court}: "
                            f"{time_result.get('error')}"
                        )
                        continue

                    print(
                        f"[BOOK_COURT] End time set to '{bc.end_time_str}' ✓  (court {bc.court})"
                    )
                    self._wait_after_action(page, "after popup end-time fill", 500)

                    # Click OK via Playwright locator — waits for actionability properly.
                    print(f"[BOOK_COURT] Clicking OK to create booking (court {bc.court})")
                    try:
                        save_locator.click(timeout=5000)
                    except (PlaywrightTimeoutError, Error) as e:
                        court_status[bc.court] = False
                        print(f"[BOOK_COURT] ERROR clicking OK for court {bc.court}: {e}")
                        continue

                    self._wait_after_action(page, "after OK click", 1000)
                    page.wait_for_load_state("networkidle")
                    court_status[bc.court] = True
                    print(f"[BOOK_COURT] Booking created ✓  (court {bc.court})")

                    if court_status.get(bc.court):
                        courts_booked.append(bc.court)

                print(f"[BOOK_COURT] Flow complete. Courts booked: {courts_booked}")
                print(f"[BOOK_COURT] Per-court status: {court_status}")
                return BookCourtResult(
                    success=len(courts_booked) > 0,
                    courts_booked=courts_booked,
                    court_status=court_status,
                    message=f"Booking created for courts: {courts_booked}",
                )

            except Exception as e:
                print(f"[BOOK_COURT] ERROR: {e}")
                return BookCourtResult(success=False, courts_booked=[], court_status={}, message=str(e))
            finally:
                browser.close()

    def book_first_n_free_courts(self, target_date: date, n: int) -> ActionResult:
        self.settings.validate_booking()
        if n <= 0:
            return ActionResult(requested=0, completed=0)
        if self.settings.dry_run:
            return ActionResult(requested=n, completed=0)

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.settings.headless)
            page = browser.new_page()
            try:
                self._login(page)
                self._open_scheduler_for_date(page, target_date)
                completed = self._click_first_n_slots(
                    page=page,
                    slot_selector=self.settings.free_slot_selector,
                    within_slot_action_selector=self.settings.book_button_within_slot_selector,
                    text_filter=self.settings.free_slot_text,
                    count=n,
                )
                return ActionResult(requested=n, completed=completed)
            finally:
                browser.close()

    def cancel_n_reserved_courts(self, target_date: date, n: int) -> ActionResult:
        self.settings.validate_cancellation()
        if n <= 0:
            return ActionResult(requested=0, completed=0)
        if self.settings.dry_run:
            return ActionResult(requested=n, completed=0)

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.settings.headless)
            page = browser.new_page()
            try:
                self._login(page)
                self._open_scheduler_for_date(page, target_date)
                completed = self._click_first_n_slots(
                    page=page,
                    slot_selector=self.settings.reserved_slot_selector,
                    within_slot_action_selector=self.settings.cancel_button_within_slot_selector,
                    text_filter=self.settings.reserved_slot_text,
                    count=n,
                    confirm_selector=self.settings.cancel_confirm_selector,
                )
                return ActionResult(requested=n, completed=completed)
            finally:
                browser.close()

    def _login(self, page: Page) -> None:
        print(f"[LOGIN] Navigating to: {self.settings.booking_login_url}")
        page.goto(self.settings.booking_login_url, wait_until="domcontentloaded")
        print(f"[LOGIN] Page loaded, current URL: {page.url}")
        
        # Wait for network to settle
        print("[LOGIN] Waiting for network to settle (networkidle)...")
        page.wait_for_load_state("networkidle")
        print("[LOGIN] Network settled")

        if self.settings.login_preclick_selector:
            try:
                print(f"[LOGIN] Clicking preclick selector: {self.settings.login_preclick_selector}")
                page.locator(self.settings.login_preclick_selector).first.click(timeout=3000)
                print("[LOGIN] Preclick successful")
            except (PlaywrightTimeoutError, Error) as e:
                print(f"[LOGIN] Preclick failed (optional): {e}")
                pass

        print(f"[LOGIN] Filling username with selector: {self.settings.login_username_selector}")
        page.locator(self.settings.login_username_selector).fill(self.settings.booking_username)
        print("[LOGIN] Username filled ✓")
        self._wait_after_action(page, "after username fill")
        
        print(f"[LOGIN] Filling password with selector: {self.settings.login_password_selector}")
        page.locator(self.settings.login_password_selector).fill(self.settings.booking_password)
        print("[LOGIN] Password filled ✓")
        self._wait_after_action(page, "after password fill")
        
        # Click submit - simple direct click like console
        print("[LOGIN] Waiting 500ms before submit click...")
        page.wait_for_timeout(500)
        
        print(f"[LOGIN] Clicking submit button with selector: {self.settings.login_submit_selector}")
        page.evaluate("selector => document.querySelector(selector).click()", self.settings.login_submit_selector)
        print("[LOGIN] Submit clicked ✓")
        self._wait_after_action(page, "after submit click", 1000)
        
        print("[LOGIN] Waiting for networkidle after submit...")
        page.wait_for_load_state("networkidle")
        print(f"[LOGIN] Final URL after login: {page.url}")
        print("[LOGIN] Login flow completed ✓")

    def _open_scheduler_for_date(self, page: Page, target_date: date) -> None:
        page.goto(self.settings.booking_base_url, wait_until="domcontentloaded")
        date_text = target_date.strftime("%d.%m.%Y")

        date_input = page.locator(self.settings.date_picker_selector).first
        date_input.click()
        date_input.fill(date_text)

        if self.settings.apply_date_button_selector:
            page.locator(self.settings.apply_date_button_selector).first.click()

        page.wait_for_timeout(1000)

    def _click_first_n_slots(
        self,
        page: Page,
        slot_selector: str,
        within_slot_action_selector: str | None,
        text_filter: str | None,
        count: int,
        confirm_selector: str | None = None,
    ) -> int:
        clicked = 0
        slots = page.locator(slot_selector)
        total = slots.count()

        for idx in range(total):
            if clicked >= count:
                break

            slot = slots.nth(idx)
            slot_text = slot.inner_text().strip() if text_filter else ""
            if text_filter and text_filter.lower() not in slot_text.lower():
                continue

            if within_slot_action_selector:
                slot.locator(within_slot_action_selector).first.click()
            else:
                slot.click()

            if confirm_selector:
                try:
                    page.locator(confirm_selector).first.click(timeout=2000)
                except (PlaywrightTimeoutError, Error):
                    pass

            clicked += 1
            page.wait_for_timeout(400)

        return clicked


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Booking site direct runner")
    parser.add_argument("--loginnow", action="store_true", default=False, help="Test login flow")
    parser.add_argument("--dayschedulenow", action="store_true", default=False, help="Open day schedule")
    parser.add_argument("--dayplusnow", action="store_true", default=False, help="Open day+N schedule")
    parser.add_argument("--day-offset", type=int, default=3, help="Day offset for --dayplusnow / --clickblocknow")
    parser.add_argument("--clickblocknow", action="store_true", default=False, help="Click a single time cell block (opens popup)")
    parser.add_argument("--block-id", type=str, default="1_7", help="Block id suffix, e.g. '1_7'")
    parser.add_argument("--bookcourtnow", action="store_true", default=False, help="Check availability and open booking popup with end time filled")
    parser.add_argument("--start-time", type=str, default="10:30", help="Booking start time H:M (e.g. 10:30 or 14:0)")
    parser.add_argument("--duration", type=float, default=2.0, help="Duration in hours (e.g. 2.0 or 1.5)")
    parser.add_argument("--courts", type=int, nargs="+", default=[1], help="Court numbers 1-indexed (e.g. 1 2 8 9)")
    return parser.parse_args()


def _main() -> int:
    load_dotenv()
    args = _parse_args()
    settings = from_env()
    client = BookingSiteClient(settings)

    if args.loginnow:
        result = client.test_login()
        print(f"LOGIN success={result.success} url={result.current_url} message='{result.message}'")
        return 0 if result.success else 1

    if args.dayschedulenow:
        result = client.get_day_schedule()
        print(f"DAY_SCHEDULE success={result.success} url={result.current_url} message='{result.message}'")
        return 0 if result.success else 1

    if args.dayplusnow:
        result = client.get_day_plus_n_schedule(n=args.day_offset)
        print(f"DAY_PLUS_N success={result.success} url={result.current_url} message='{result.message}'")
        return 0 if result.success else 1

    if args.clickblocknow:
        result = client.click_time_block(block_id=args.block_id, day_offset=args.day_offset)
        print(f"CLICK_BLOCK success={result.success} url={result.current_url} message='{result.message}'")
        return 0 if result.success else 1

    if args.bookcourtnow:
        result = client.book_court_by_time(
            start_time=args.start_time,
            duration=args.duration,
            courts=args.courts,
            day_offset=args.day_offset,
        )
        print(
            f"BOOK_COURT success={result.success} "
            f"courts_booked={result.courts_booked} court_status={result.court_status} "
            f"message='{result.message}'"
        )
        return 0 if result.success else 1

    print("No action selected. Use --loginnow, --dayschedulenow, --dayplusnow, --clickblocknow, or --bookcourtnow.")
    return 1


if __name__ == "__main__":
    raise SystemExit(_main())
