from __future__ import annotations

import argparse
import sys
import time
import uuid
from datetime import datetime

from model import Alarm, STATUS_FIRED, STATUS_SCHEDULED
from storage import DEFAULT_STORAGE_FILE, load_alarms, save_alarms
from time_parser import parse_alarm_time


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="alarm_clock", description="Minimal CLI alarm clock")
    subparsers = parser.add_subparsers(dest="command", required=True)

    add_parser = subparsers.add_parser("add", help="Add a new alarm")
    add_group = add_parser.add_mutually_exclusive_group(required=True)
    add_group.add_argument("--at", metavar="HH:MM[:SS]", help="Alarm time in local clock time")
    add_group.add_argument("--in", dest="in_", metavar="10s|5m|1h", help="Alarm time relative to now")
    add_parser.add_argument("--label", default="", help="Optional alarm label")

    subparsers.add_parser("list", help="List alarms")

    remove_parser = subparsers.add_parser("remove", help="Remove an alarm")
    remove_parser.add_argument("id", help="Alarm id")

    subparsers.add_parser("run", help="Run the alarm loop")
    return parser


def format_alarm(alarm: Alarm) -> str:
    label = f" | {alarm.label}" if alarm.label else ""
    return f"{alarm.id} | {alarm.when.strftime('%Y-%m-%d %H:%M:%S')} | {alarm.status}{label}"


def add_alarm(args: argparse.Namespace) -> int:
    try:
        when = parse_alarm_time(at=args.at, in_=args.in_)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    alarm = Alarm(
        id=uuid.uuid4().hex[:8],
        when=when,
        label=args.label.strip(),
    )

    alarms = load_alarms(DEFAULT_STORAGE_FILE)
    alarms.append(alarm)
    save_alarms(alarms, DEFAULT_STORAGE_FILE)

    print(f"Added alarm: {format_alarm(alarm)}")
    return 0


def list_alarms(_: argparse.Namespace) -> int:
    alarms = load_alarms(DEFAULT_STORAGE_FILE)
    if not alarms:
        print("No alarms scheduled.")
        return 0

    for alarm in sorted(alarms, key=lambda item: item.when):
        print(format_alarm(alarm))
    return 0


def remove_alarm(args: argparse.Namespace) -> int:
    alarms = load_alarms(DEFAULT_STORAGE_FILE)
    kept = [alarm for alarm in alarms if alarm.id != args.id]

    if len(kept) == len(alarms):
        print(f"error: alarm id not found: {args.id}", file=sys.stderr)
        return 1

    save_alarms(kept, DEFAULT_STORAGE_FILE)
    print(f"Removed alarm: {args.id}")
    return 0


def run_loop(_: argparse.Namespace) -> int:
    try:
        while True:
            alarms = load_alarms(DEFAULT_STORAGE_FILE)
            pending = [alarm for alarm in alarms if alarm.status == STATUS_SCHEDULED]

            if not pending:
                print("No scheduled alarms. Exiting.")
                return 0

            next_alarm = min(pending, key=lambda item: item.when)
            seconds_to_wait = (next_alarm.when - datetime.now()).total_seconds()
            if seconds_to_wait > 0:
                print(f"Next alarm: {format_alarm(next_alarm)}")
                time.sleep(seconds_to_wait)

            refreshed = load_alarms(DEFAULT_STORAGE_FILE)
            for alarm in refreshed:
                if alarm.id == next_alarm.id and alarm.status == STATUS_SCHEDULED:
                    alarm.status = STATUS_FIRED
                    alarm.fired_at = datetime.now()
                    print(f"\aALARM: {alarm.label or alarm.id} at {alarm.fired_at.strftime('%H:%M:%S')}")
                    save_alarms(refreshed, DEFAULT_STORAGE_FILE)
                    break
    except KeyboardInterrupt:
        print("\nStopped.")
        return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "add":
        return add_alarm(args)
    if args.command == "list":
        return list_alarms(args)
    if args.command == "remove":
        return remove_alarm(args)
    if args.command == "run":
        return run_loop(args)

    parser.error("Unknown command")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
