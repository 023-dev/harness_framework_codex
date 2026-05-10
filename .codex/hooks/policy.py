#!/usr/bin/env python3
"""Shared helpers for Codex lifecycle hooks."""

from __future__ import annotations

import json
import re
import sys
from typing import Any


DESTRUCTIVE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("rm -rf", re.compile(r"\brm\s+-[^\s]*r[^\s]*f\b|\brm\s+-[^\s]*f[^\s]*r\b")),
    ("git push --force", re.compile(r"\bgit\s+push\b.*(?:--force|-f)\b")),
    ("git reset --hard", re.compile(r"\bgit\s+reset\s+--hard\b")),
    ("DROP TABLE", re.compile(r"\bDROP\s+TABLE\b", re.IGNORECASE)),
)


def read_hook_input() -> dict[str, Any]:
    raw = sys.stdin.read()
    if not raw.strip():
        return {}
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return payload if isinstance(payload, dict) else {}


def command_from_payload(payload: dict[str, Any]) -> str:
    tool_input = payload.get("tool_input")
    if isinstance(tool_input, dict):
        command = tool_input.get("command") or tool_input.get("cmd")
        if isinstance(command, str):
            return command
    return ""


def destructive_reason(command: str) -> str | None:
    for label, pattern in DESTRUCTIVE_PATTERNS:
        if pattern.search(command):
            return f"Blocked potentially destructive command ({label})."
    return None


def write_json(value: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(value, ensure_ascii=False))
