from booking_manager.decision import compute_courts_needed, compute_courts_to_cancel


def test_courts_needed_rounding():
    assert compute_courts_needed(0) == 0
    assert compute_courts_needed(1) == 1
    assert compute_courts_needed(4) == 1
    assert compute_courts_needed(5) == 2
    assert compute_courts_needed(7) == 2
    assert compute_courts_needed(8) == 2


def test_courts_to_cancel():
    assert compute_courts_to_cancel(4, 2) == 2
    assert compute_courts_to_cancel(4, 4) == 0
    assert compute_courts_to_cancel(4, 0) == 4
    assert compute_courts_to_cancel(0, 0) == 0
