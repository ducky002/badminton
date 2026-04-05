#!/usr/bin/env python3
"""
Calculate DevExpress scheduler cell indices from human-readable booking parameters.

Cell ID format in the scheduler: {i}_{j}
  i = court column index  = court_number - 1
  j = time slot row index:  7:00 → 0,  7:30 → 1,  8:00 → 2, ...
      formula: j = (hour - 7) * 2 + minute // 30

Usage (standalone):
  python cell_calculator.py --start_time 10:30 --duration 2 --courts 1 2
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from typing import List, Tuple


@dataclass
class BookingCells:
    """All cell information needed to check and book one court slot."""
    court: int
    i: int            # court column index (court - 1)
    j: int            # starting time row index
    d_slots: int      # number of 30-min slots for the duration
    cell_ids: List[str]    # all IDs to check, e.g. ['1_7', '1_8', '1_9', '1_10']
    first_cell: str        # the cell to click, e.g. '1_7'
    end_time_str: str      # end time for popup text field, e.g. '12:30'
    end_time_hidden: int   # HHMM int for popup hidden input, e.g. 1230


def parse_time(time_str: str) -> Tuple[int, int]:
    """Parse 'H:M' or 'H:MM' string to (hour, minute)."""
    parts = time_str.strip().split(":")
    return int(parts[0]), int(parts[1])


def add_duration(hour: int, minute: int, duration_hours: float) -> Tuple[int, int]:
    """Return (end_hour, end_minute) after adding duration_hours to start time."""
    total_minutes = hour * 60 + minute + round(duration_hours * 60)
    return total_minutes // 60, total_minutes % 60


def format_time_str(hour: int, minute: int) -> str:
    """Return time as 'HH:MM' string (e.g. '09:00', '12:30')."""
    return f"{hour:02d}:{minute:02d}"


def calculate_cells(
    start_time: str,
    duration: float,
    courts: List[int],
) -> List[BookingCells]:
    """
    Calculate scheduler cell IDs and popup end-time value for each court.

    Args:
        start_time: 'H:M' format, e.g. '10:30' or '14:0'
        duration:   hours as float, e.g. 2.0 or 1.5
        courts:     court numbers (1-indexed), e.g. [1, 2]

    Returns:
        List of BookingCells, one per court.

    Index formulas:
        j = (hour - 7) * 2 + minute // 30   (7:00 = 0, each 30 min = +1)
        i = court_number - 1
    """
    hour, minute = parse_time(start_time)
    j = (hour - 7) * 2 + minute // 30
    d_slots = int(duration * 2)              # hours → 30-min slots

    end_h, end_m = add_duration(hour, minute, duration)
    end_time_str = format_time_str(end_h, end_m)
    end_time_hidden = end_h * 100 + end_m    # DevExpress HHMM format, e.g. 1230

    results: List[BookingCells] = []
    for court in courts:
        i = court - 1
        cell_ids = [f"{i}_{j + s}" for s in range(d_slots)]
        results.append(
            BookingCells(
                court=court,
                i=i,
                j=j,
                d_slots=d_slots,
                cell_ids=cell_ids,
                first_cell=f"{i}_{j}",
                end_time_str=end_time_str,
                end_time_hidden=end_time_hidden,
            )
        )
    return results


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Calculate badminton court scheduler cell indices"
    )
    parser.add_argument(
        "--start_time",
        required=True,
        help="Start time in H:M format (e.g. 10:30 or 14:0)",
    )
    parser.add_argument(
        "--duration",
        type=float,
        required=True,
        help="Duration in hours (e.g. 2.0 or 1.5)",
    )
    parser.add_argument(
        "--courts",
        type=int,
        nargs="+",
        required=True,
        help="Court numbers, space-separated (e.g. 1 2 8 9)",
    )
    args = parser.parse_args()

    bookings = calculate_cells(args.start_time, args.duration, args.courts)

    print(
        f"[CELL_CALC] start={args.start_time}  duration={args.duration}h  "
        f"courts={args.courts}  d_slots={bookings[0].d_slots if bookings else 0}"
    )
    for bc in bookings:
        print(f"[CELL_CALC] Court {bc.court}: i={bc.i}  j={bc.j}")
        print(f"[CELL_CALC]   cells to check : {bc.cell_ids}")
        print(f"[CELL_CALC]   first cell (click target): {bc.first_cell}")
        print(
            f"[CELL_CALC]   end time → text='{bc.end_time_str}'  "
            f"hidden={bc.end_time_hidden}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
