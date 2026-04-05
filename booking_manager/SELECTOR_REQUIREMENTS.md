# Selector Info Needed From You

To make live booking work on this website, I need these exact selectors (prefer `#id`, otherwise stable CSS):

## 1) Login page

- `LOGIN_USERNAME_SELECTOR`: username/email textbox
- `LOGIN_PASSWORD_SELECTOR`: password textbox
- `LOGIN_SUBMIT_SELECTOR`: login button
- `LOGIN_PRECLICK_SELECTOR` (optional): cookie popup close/accept button

## 2) Scheduler page + date filter

- `DATE_PICKER_SELECTOR`: input that changes scheduler date
- `APPLY_DATE_BUTTON_SELECTOR` (optional): button to apply selected date

## 3) Free slot booking

- `FREE_SLOT_SELECTOR`: selector that matches each free slot card/cell
- `BOOK_BUTTON_WITHIN_SLOT_SELECTOR` (optional): book button inside a free slot
- `FREE_SLOT_TEXT` (optional): free-state text, e.g. "Volny"

## 4) Reserved slot cancellation

- `RESERVED_SLOT_SELECTOR`: selector that matches each booked slot card/cell
- `CANCEL_BUTTON_WITHIN_SLOT_SELECTOR` (optional): cancel button inside reserved slot
- `CANCEL_CONFIRM_SELECTOR` (optional): popup confirm button selector
- `RESERVED_SLOT_TEXT` (optional): reserved-state text, e.g. "Rezervovano"

## 5) Data format details I also need

- Date input format expected by date picker (`dd.mm.yyyy` or other).
- How to identify "first 4 free courts" when many time rows exist:
  - Is there a fixed Sunday time block?
  - Should the bot choose earliest times?
- Whether cancellation needs a reason/comment popup.
- Whether login has 2FA/CAPTCHA.

## Recommended way to gather selectors

1. Open website in Chrome.
2. Right-click target element -> Inspect.
3. Prefer `id` values first.
4. If no id, copy stable CSS selector and test it in DevTools with `$$("selector")`.
5. Share selectors; I will wire and harden them.
