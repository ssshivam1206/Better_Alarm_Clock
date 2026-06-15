from __future__ import annotations

import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import alarm_clock
from model import Alarm, STATUS_FIRED, STATUS_SCHEDULED
from storage import load_alarms, save_alarms
from time_parser import parse_alarm_time, parse_at_time, parse_relative_time


class TimeParserTests(unittest.TestCase):
    def test_parse_at_time_accepts_seconds(self) -> None:
        now = datetime(2026, 6, 15, 7, 0, 0)
        result = parse_at_time("07:30:15", now)
        self.assertEqual(result, datetime(2026, 6, 15, 7, 30, 15))

    def test_parse_relative_time_parses_minutes(self) -> None:
        now = datetime(2026, 6, 15, 7, 0, 0)
        result = parse_relative_time("5m", now)
        self.assertEqual(result, datetime(2026, 6, 15, 7, 5, 0))

    def test_parse_alarm_time_rejects_both_inputs(self) -> None:
        with self.assertRaises(ValueError):
            parse_alarm_time(at="07:30", in_="5m")


class StorageTests(unittest.TestCase):
    def test_storage_round_trip(self) -> None:
        path = ROOT / "alarms_test_round_trip.json"
        try:
            alarm = Alarm(
                id="abc123",
                when=datetime(2026, 6, 15, 7, 30, 0),
                label="Wake up",
                status=STATUS_SCHEDULED,
                created_at=datetime(2026, 6, 15, 7, 0, 0),
                fired_at=None,
            )

            save_alarms([alarm], path)
            loaded = load_alarms(path)

            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded[0].id, "abc123")
            self.assertEqual(loaded[0].label, "Wake up")
            self.assertEqual(loaded[0].status, STATUS_SCHEDULED)
            self.assertEqual(loaded[0].when, datetime(2026, 6, 15, 7, 30, 0))
        finally:
            path.unlink(missing_ok=True)

    def test_load_missing_file_returns_empty_list(self) -> None:
        path = ROOT / "alarms_test_missing.json"
        try:
            self.assertEqual(load_alarms(path), [])
        finally:
            path.unlink(missing_ok=True)


class CliSmokeTests(unittest.TestCase):
    def test_add_and_remove_alarm(self) -> None:
        path = ROOT / "alarms_test_cli.json"
        try:
            add_args = SimpleNamespace(at="07:30", in_=None, label="Test")
            remove_args = SimpleNamespace(id="abc123ff")

            with patch.object(alarm_clock, "DEFAULT_STORAGE_FILE", path), patch(
                "alarm_clock.parse_alarm_time", return_value=datetime(2026, 6, 15, 7, 30, 0)
            ), patch("alarm_clock.uuid.uuid4", return_value=SimpleNamespace(hex="abc123ffff")):

                out = io.StringIO()
                with redirect_stdout(out):
                    code = alarm_clock.add_alarm(add_args)
                self.assertEqual(code, 0)
                self.assertIn("Added alarm:", out.getvalue())

            self.assertEqual(len(load_alarms(path)), 1)

            with patch.object(alarm_clock, "DEFAULT_STORAGE_FILE", path):
                out = io.StringIO()
                with redirect_stdout(out):
                    code = alarm_clock.remove_alarm(remove_args)
                self.assertEqual(code, 0)
                self.assertIn("Removed alarm: abc123", out.getvalue())

            self.assertEqual(load_alarms(path), [])
        finally:
            path.unlink(missing_ok=True)

    def test_remove_unknown_alarm_reports_error(self) -> None:
        path = ROOT / "alarms_test_remove_missing.json"
        try:
            save_alarms([], path)

            with patch.object(alarm_clock, "DEFAULT_STORAGE_FILE", path):
                err = io.StringIO()
                with redirect_stderr(err):
                    code = alarm_clock.remove_alarm(SimpleNamespace(id="missing"))

                self.assertEqual(code, 1)
                self.assertIn("alarm id not found", err.getvalue())
        finally:
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
