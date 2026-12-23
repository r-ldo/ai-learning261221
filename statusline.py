"""Antigravity CLI custom status line script.

Reads the JSON state payload from stdin and prints a single-line summary
showing the active model (if present), 5-hour limit, 7-day (weekly) limit,
and context window usage (if present).

Usage (inside agy TUI):
    /statusline python C:/ocean-ai/work/statusline.py
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from typing import Any


def _ensure_utf8_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def _format_duration(seconds: float) -> str:
    total = max(0, int(round(seconds)))
    days, rem = divmod(total, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, _ = divmod(rem, 60)

    if days > 0:
        return f"{days}d{hours}h"
    if hours > 0:
        return f"{hours}h{minutes:02d}m" if minutes > 0 else f"{hours}h"
    return f"{minutes}m"


def _extract_reset(info: dict[str, Any]) -> str:
    reset_in = info.get("reset_in_seconds")
    if isinstance(reset_in, (int, float)):
        return _format_duration(reset_in)

    reset_time = info.get("reset_time") or info.get("resets_at")
    if isinstance(reset_time, (int, float)):
        now_ts = datetime.now(timezone.utc).timestamp()
        return _format_duration(reset_time - now_ts)
    if isinstance(reset_time, str) and reset_time.strip():
        raw = reset_time.strip()
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        try:
            target = datetime.fromisoformat(raw)
            if target.tzinfo is None:
                target = target.replace(tzinfo=timezone.utc)
            now = datetime.now(timezone.utc)
            return _format_duration((target - now).total_seconds())
        except ValueError:
            return ""
    return ""


def _extract_remaining_pct(info: dict[str, Any]) -> str | None:
    frac = info.get("remaining_fraction")
    if isinstance(frac, (int, float)):
        pct = max(0.0, min(100.0, frac * 100.0))
        return f"{round(pct)}%"

    rem_pct = info.get("remaining_percentage")
    if isinstance(rem_pct, (int, float)):
        pct = max(0.0, min(100.0, float(rem_pct)))
        return f"{round(pct)}%"

    used_pct = info.get("used_percentage")
    if isinstance(used_pct, (int, float)):
        pct = max(0.0, min(100.0, 100.0 - float(used_pct)))
        return f"{round(pct)}%"

    rem_amount = info.get("remaining_amount")
    if isinstance(rem_amount, (int, float)):
        return str(int(rem_amount) if float(rem_amount).is_integer() else rem_amount)

    return None


def _classify_bucket(key: str, info: dict[str, Any]) -> str:
    text = " ".join(
        str(x)
        for x in (key, info.get("id", ""), info.get("name", ""), info.get("window", ""))
    ).lower()
    if any(token in text for token in ("5h", "five_hour", "five-hour", "5-hour", "five hour", "hourly")):
        return "5h"
    if any(token in text for token in ("7d", "seven_day", "seven-day", "7-day", "seven day", "week", "weekly")):
        return "7d"
    return "other"


def _format_bucket(label: str, info: dict[str, Any]) -> str:
    pct = _extract_remaining_pct(info)
    reset = _extract_reset(info)
    value = pct if pct is not None else "?"
    if reset:
        return f"{label} {value} ({reset})"
    return f"{label} {value}"


def _collect_quota_buckets(payload: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}

    quota = payload.get("quota")
    if isinstance(quota, dict):
        for key, value in quota.items():
            if not isinstance(value, dict) or value.get("disabled"):
                continue
            result[str(key)] = value

    # Fallback: support rate_limits shape if present.
    rate_limits = payload.get("rate_limits")
    if isinstance(rate_limits, dict):
        for key, value in rate_limits.items():
            if isinstance(value, dict) and str(key) not in result:
                result[str(key)] = value

    return result


def build_status_line(payload: dict[str, Any]) -> str:
    parts: list[str] = []

    model = payload.get("model")
    if isinstance(model, dict):
        name = model.get("display_name") or model.get("id")
        if name:
            parts.append(str(name))
    elif isinstance(model, str) and model:
        parts.append(model)

    buckets = _collect_quota_buckets(payload)
    five_hour: str | None = None
    seven_day: str | None = None
    others: list[str] = []

    for key, info in buckets.items():
        kind = _classify_bucket(key, info)
        if kind == "5h" and five_hour is None:
            five_hour = _format_bucket("5h", info)
        elif kind == "7d" and seven_day is None:
            seven_day = _format_bucket("7d", info)
        else:
            short_key = key.replace("gemini-", "")
            others.append(_format_bucket(short_key, info))

    parts.append(five_hour if five_hour else "5h -")
    parts.append(seven_day if seven_day else "7d -")
    parts.extend(others)

    ctx = payload.get("context_window")
    if isinstance(ctx, dict):
        used = ctx.get("used_percentage")
        if isinstance(used, (int, float)):
            parts.append(f"ctx {round(used)}%")

    return " | ".join(parts)


def main() -> int:
    _ensure_utf8_stdout()
    raw = sys.stdin.read().strip()
    if not raw:
        print("5h - | 7d -")
        return 0
    try:
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            print("5h - | 7d -")
            return 0
    except json.JSONDecodeError:
        print("5h - | 7d -")
        return 0

    print(build_status_line(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
