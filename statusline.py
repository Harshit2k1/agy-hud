"""Custom statusline script for Antigravity CLI (agy).

Reads the JSON session state payload from stdin and prints a right-aligned
status line showing:
  - Current chat context window usage (used / total tokens & percentage)
  - Account quota remaining (5-hour and weekly limits with reset countdown)
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from datetime import datetime, timezone
from typing import Any

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

RESET = "\x1b[0m"
DIM = "\x1b[2m"
CYAN = "\x1b[36m"
GREEN = "\x1b[32m"
YELLOW = "\x1b[33m"
RED = "\x1b[31m"


def visible_len(text: str) -> int:
    """Return the printable character length of text, ignoring ANSI escapes."""
    return len(ANSI_RE.sub("", text))


def format_tokens(count: int | float) -> str:
    """Format token counts compactly (e.g., 850, 149.3k, 1.0M)."""
    n = float(count)
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}k"
    return str(int(round(n)))


def format_duration(seconds: int | float | None) -> str:
    """Format seconds into a compact countdown like 4h15m or 6d23h."""
    if seconds is None or seconds < 0:
        return ""
    total = int(seconds)
    days, rem = divmod(total, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, _ = divmod(rem, 60)
    if days > 0:
        return f"{days}d{hours}h"
    if hours > 0:
        return f"{hours}h{minutes:02d}m"
    return f"{minutes}m"


def parse_reset_seconds(bucket: dict[str, Any], now: datetime | None = None) -> int | None:
    """Extract reset countdown in seconds from reset_in_seconds or reset_time."""
    if bucket.get("reset_in_seconds") is not None:
        return max(0, int(bucket["reset_in_seconds"]))
    reset_time = bucket.get("reset_time")
    if isinstance(reset_time, str) and reset_time:
        try:
            target = datetime.fromisoformat(reset_time.replace("Z", "+00:00"))
            ref = now or datetime.now(timezone.utc)
            return max(0, int((target - ref).total_seconds()))
        except ValueError:
            return None
    return None


def color_for_usage_pct(used_pct: float) -> str:
    """Return ANSI color for context usage percentage (lower is greener)."""
    if used_pct >= 85:
        return RED
    if used_pct >= 60:
        return YELLOW
    return GREEN


def color_for_remaining_pct(rem_pct: float) -> str:
    """Return ANSI color for remaining quota percentage (higher is greener)."""
    if rem_pct < 20:
        return RED
    if rem_pct < 50:
        return YELLOW
    return GREEN


def format_context(payload: dict[str, Any]) -> str:
    """Format the context window segment."""
    cw = payload.get("context_window") or {}
    size = cw.get("context_window_size") or 0
    used_pct = cw.get("used_percentage")
    total_in = cw.get("total_input_tokens") or 0
    total_out = cw.get("total_output_tokens") or 0
    used_tokens = total_in + total_out

    if size <= 0:
        return f"{DIM}Ctx: --/--{RESET}"

    if used_pct is None:
        used_pct = (used_tokens / size) * 100.0
    elif used_tokens == 0 and used_pct > 0:
        used_tokens = int(round((used_pct / 100.0) * size))

    color = color_for_usage_pct(float(used_pct))
    return (
        f"{DIM}Ctx:{RESET} "
        f"{color}{format_tokens(used_tokens)}/{format_tokens(size)} "
        f"({float(used_pct):.1f}%){RESET}"
    )


def _find_bucket(quota: dict[str, Any], keyword: str) -> dict[str, Any] | None:
    """Find a quota bucket matching a keyword like '5h' or 'weekly'."""
    for key, val in quota.items():
        if keyword in key.lower() and isinstance(val, dict):
            return val
    return None


def _format_bucket(label: str, bucket: dict[str, Any], now: datetime | None = None) -> str:
    """Format a single quota bucket as '5h: 86% (4h15m)'."""
    frac = bucket.get("remaining_fraction")
    if frac is None:
        return f"{DIM}{label}: --{RESET}"
    pct = float(frac) * 100.0
    color = color_for_remaining_pct(pct)
    reset_secs = parse_reset_seconds(bucket, now=now)
    reset_str = format_duration(reset_secs)
    suffix = f" {DIM}({reset_str}){RESET}" if reset_str else ""
    return f"{DIM}{label}:{RESET} {color}{pct:.0f}%{RESET}{suffix}"


def format_quota(payload: dict[str, Any], now: datetime | None = None) -> str:
    """Format the 5-hour and weekly quota segments."""
    quota = payload.get("quota") or {}
    if not isinstance(quota, dict) or not quota:
        return f"{DIM}Quota: --{RESET}"

    parts: list[str] = []
    b_5h = _find_bucket(quota, "5h")
    b_wk = _find_bucket(quota, "weekly")

    if b_5h is not None:
        parts.append(_format_bucket("5h", b_5h, now=now))
    if b_wk is not None:
        parts.append(_format_bucket("Wk", b_wk, now=now))

    if not parts:
        for key, val in quota.items():
            if isinstance(val, dict):
                parts.append(_format_bucket(key, val, now=now))

    return "  ".join(parts) if parts else f"{DIM}Quota: --{RESET}"


def render_statusline(payload: dict[str, Any], now: datetime | None = None) -> str:
    """Render the full right-aligned status line string."""
    ctx_str = format_context(payload)
    quota_str = format_quota(payload, now=now)
    content = f"{ctx_str}  {DIM}|{RESET}  {quota_str}"

    width = payload.get("terminal_width")
    if not isinstance(width, int) or width <= 0:
        width = shutil.get_terminal_size((80, 24)).columns

    pad = max(0, width - visible_len(content) - 2)
    return (" " * pad) + content


def main() -> int:
    """Entry point: read JSON from stdin and print the formatted status line."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    raw = sys.stdin.read().strip()
    if not raw:
        payload: dict[str, Any] = {}
    else:
        try:
            loaded = json.loads(raw)
            payload = loaded if isinstance(loaded, dict) else {}
        except json.JSONDecodeError:
            payload = {}

    print(render_statusline(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
