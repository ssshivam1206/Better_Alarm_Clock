from __future__ import annotations

import re
from datetime import datetime, timedelta

_RELATIVE_RE = re.compile(r"^(?P<amount>\d+)(?P<unit>[smh])$")


def parse_alarm_time(*, at: str | None = None, in_: str | None = None, now: datetime | None = None) -> datetime:
    if (at is None) == (in_ is None):
        raise ValueError("Provide exactly one of --at or --in")

    current = now or datetime.now()
    if at is not None:
        return parse_at_time(at, current)
    return parse_relative_time(in_, current)


def parse_at_time(value: str, now: datetime | None = None) -> datetime:
    current = now or datetime.now()
    parts = value.split(":")
    if len(parts) not in (2, 3):
        raise ValueError("Time must use HH:MM or HH:MM:SS")

    try:
        hour = int(parts[0])
        minute = int(parts[1])
        second = int(parts[2]) if len(parts) == 3 else 0
    except ValueError as exc:
        raise ValueError("Time must contain only digits") from exc

    if not (0 <= hour <= 23 and 0 <= minute <= 59 and 0 <= second <= 59):
        raise ValueError("Invalid clock time")

    scheduled = current.replace(hour=hour, minute=minute, second=second, microsecond=0)
    if scheduled <= current:
        scheduled += timedelta(days=1)
    return scheduled


def parse_relative_time(value: str, now: datetime | None = None) -> datetime:
    current = now or datetime.now()
    match = _RELATIVE_RE.match(value.strip())
    if not match:
        raise ValueError("Relative time must look like 10s, 5m, or 1h")

    amount = int(match.group("amount"))
    unit = match.group("unit")

    if amount <= 0:
        raise ValueError("Relative time must be greater than zero")

    if unit == "s":
        delta = timedelta(seconds=amount)
    elif unit == "m":
        delta = timedelta(minutes=amount)
    else:
        delta = timedelta(hours=amount)

    return current + delta

