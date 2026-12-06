"""Unit tests for statusline.py."""

import json
import subprocess
import sys
import unittest
from datetime import datetime, timezone

import statusline


class TestStatusLine(unittest.TestCase):
    def test_format_tokens(self) -> None:
        self.assertEqual(statusline.format_tokens(500), "500")
        self.assertEqual(statusline.format_tokens(149318), "149.3k")
        self.assertEqual(statusline.format_tokens(1048576), "1.0M")

    def test_format_duration(self) -> None:
        self.assertEqual(statusline.format_duration(None), "")
        self.assertEqual(statusline.format_duration(300), "5m")
        self.assertEqual(statusline.format_duration(4 * 3600 + 15 * 60), "4h15m")
        self.assertEqual(statusline.format_duration(6 * 86400 + 23 * 3600), "6d23h")

    def test_empty_payload_graceful(self) -> None:
        rendered = statusline.render_statusline({"terminal_width": 80})
        plain = statusline.ANSI_RE.sub("", rendered)
        self.assertIn("Ctx: --/--", plain)
        self.assertIn("Quota: --", plain)
        self.assertEqual(len(plain), 78)  # 80 - 2 margin

    def test_full_payload_right_aligned(self) -> None:
        now = datetime(2026, 12, 5, 23, 50, 0, tzinfo=timezone.utc)
        payload = {
            "terminal_width": 120,
            "context_window": {
                "total_input_tokens": 88244,
                "total_output_tokens": 61074,
                "context_window_size": 1048576,
                "used_percentage": 14.24,
            },
            "quota": {
                "gemini-5h": {
                    "remaining_fraction": 0.8589,
                    "reset_time": "2026-12-06T04:05:00Z",
                },
                "gemini-weekly": {
                    "remaining_fraction": 0.9647,
                    "reset_in_seconds": 6 * 86400 + 23 * 3600,
                },
            },
        }
        rendered = statusline.render_statusline(payload, now=now)
        plain = statusline.ANSI_RE.sub("", rendered)
        self.assertIn("Ctx: 149.3k/1.0M (14.2%)", plain)
        self.assertIn("5h: 86% (4h15m)", plain)
        self.assertIn("Wk: 96% (6d23h)", plain)
        self.assertTrue(plain.startswith(" "))
        self.assertEqual(len(plain), 118)  # 120 - 2 margin

    def test_narrow_terminal_no_negative_pad(self) -> None:
        payload = {
            "terminal_width": 20,
            "context_window": {
                "total_input_tokens": 1000,
                "total_output_tokens": 500,
                "context_window_size": 100000,
                "used_percentage": 1.5,
            },
        }
        rendered = statusline.render_statusline(payload)
        plain = statusline.ANSI_RE.sub("", rendered)
        self.assertFalse(plain.startswith(" "))

    def test_cli_stdin_invalid_json(self) -> None:
        proc = subprocess.run(
            [sys.executable, "statusline.py"],
            input="not-json",
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        plain = statusline.ANSI_RE.sub("", proc.stdout.strip())
        self.assertIn("Ctx: --/--", plain)

    def test_cli_stdin_valid_json(self) -> None:
        sample = json.dumps(
            {
                "terminal_width": 100,
                "context_window": {
                    "total_input_tokens": 50000,
                    "total_output_tokens": 10000,
                    "context_window_size": 1000000,
                    "used_percentage": 6.0,
                },
                "quota": {
                    "gemini-5h": {"remaining_fraction": 0.86, "reset_in_seconds": 3600}
                },
            }
        )
        proc = subprocess.run(
            [sys.executable, "statusline.py"],
            input=sample,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        plain = statusline.ANSI_RE.sub("", proc.stdout.rstrip("\r\n"))
        self.assertIn("60.0k/1.0M (6.0%)", plain)
        self.assertIn("5h: 86% (1h00m)", plain)
        self.assertEqual(len(plain), 98)


if __name__ == "__main__":
    unittest.main()
