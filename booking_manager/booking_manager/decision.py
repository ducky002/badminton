import math


def compute_courts_needed(people_count: int, players_per_court: int = 4) -> int:
    if people_count <= 0:
        return 0
    return math.ceil(people_count / players_per_court)


def compute_courts_to_cancel(total_booked: int, courts_needed: int) -> int:
    if total_booked <= 0:
        return 0
    return max(total_booked - max(courts_needed, 0), 0)
