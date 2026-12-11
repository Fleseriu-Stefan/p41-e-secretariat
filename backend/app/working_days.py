from collections.abc import Set
from datetime import date


def orthodox_holidays(year: int) -> set[date]:
    raise NotImplementedError


def add_working_days(
    start: date, n: int, holidays: Set[date], academic_calendar: Set[date]
) -> date:
    raise NotImplementedError
