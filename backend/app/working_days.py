from collections.abc import Set
from datetime import date, timedelta

from dateutil.easter import EASTER_ORTHODOX, easter


def orthodox_holidays(year: int) -> set[date]:
    """Return Orthodox Good Friday, Easter, and Pentecost dates for the year."""
    easter_sunday = easter(year, method=EASTER_ORTHODOX)
    return {easter_sunday + timedelta(days=offset) for offset in (-2, 0, 1, 49, 50)}


def add_working_days(
    start: date, n: int, holidays: Set[date], academic_calendar: Set[date]
) -> date:
    """Count eligible dates after start. Zero returns the original date."""
    if n < 0:
        raise ValueError("The number of working days must be nonnegative.")

    day = start
    while n:
        day += timedelta(days=1)
        if day.weekday() < 5 and day not in holidays and day not in academic_calendar:
            n -= 1
    return day
