from datetime import date

import pytest

from app.working_days import add_working_days, orthodox_holidays


def test_counts_from_the_day_after_start_and_skips_weekends():
    assert add_working_days(date(2026, 6, 5), 1, set(), set()) == date(2026, 6, 8)


def test_skips_supplied_holidays_and_closures_across_years():
    start = date(2026, 12, 31)
    holidays = {date(2027, 1, 1)}
    academic_calendar = {date(2027, 1, 1), date(2027, 1, 4)}

    assert add_working_days(start, 1, holidays, academic_calendar) == date(2027, 1, 5)


def test_zero_returns_start_even_on_a_closed_day():
    start = date(2026, 12, 25)
    assert add_working_days(start, 0, {start}, set()) == start


def test_rejects_negative_days():
    with pytest.raises(ValueError):
        add_working_days(date(2026, 4, 9), -1, set(), set())


def test_orthodox_easter_and_pentecost_dates_in_2026():
    assert orthodox_holidays(2026) == {
        date(2026, 4, 10),
        date(2026, 4, 12),
        date(2026, 4, 13),
        date(2026, 5, 31),
        date(2026, 6, 1),
    }


@pytest.mark.parametrize(
    ("start", "expected"),
    [(date(2026, 4, 9), date(2026, 4, 14)), (date(2026, 5, 29), date(2026, 6, 2))],
)
def test_working_days_skip_easter_and_pentecost(start, expected):
    assert add_working_days(start, 1, orthodox_holidays(2026), set()) == expected
