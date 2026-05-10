#!/usr/bin/env python3
"""Run project validation when a Codex turn stops."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import importlib.util
from pathlib import Path
from typing import Any


MAX_OUTPUT_CHARS = 4000


def read_hook_input() -> dict[str, Any]:
    raw = sys.stdin.read()
    if not raw.strip():
        return {}
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return payload if isinstance(payload, dict) else {}


def project_root(payload: dict[str, Any]) -> Path:
    cwd = Path(payload.get("cwd") or os.getcwd()).resolve()
    current = cwd
    while True:
        if (current / ".codex").is_dir():
            return current
        if current.parent == current:
            return cwd
        current = current.parent


def validation_commands(root: Path) -> list[list[str]]:
    commands: list[list[str]] = []
    if (root / "scripts" / "test_codex_hooks.py").exists():
        commands.append(["python3", "scripts/test_codex_hooks.py"])
    if (root / "scripts" / "test_execute.py").exists() and importlib.util.find_spec("pytest") is not None:
        commands.append(["python3", "-m", "pytest", "scripts/test_execute.py"])
        return commands
    if (root / "package.json").exists():
        scripts = json.loads((root / "package.json").read_text(encoding="utf-8")).get("scripts", {})
        if "lint" in scripts:
            commands.append(["npm", "run", "lint"])
        if "build" in scripts:
            commands.append(["npm", "run", "build"])
        if "test" in scripts:
            commands.append(["npm", "test"])
        return commands
    return commands


def run_command(root: Path, command: list[str]) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        command,
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        timeout=150,
    )


def tail(text: str) -> str:
    return text[-MAX_OUTPUT_CHARS:]


def block_with_reason(reason: str) -> None:
    sys.stdout.write(
        json.dumps(
            {
                "decision": "block",
                "reason": reason,
            },
            ensure_ascii=False,
        )
    )


def main() -> int:
    payload = read_hook_input()
    if payload.get("stop_hook_active"):
        sys.stdout.write("{}")
        return 0

    root = project_root(payload)
    for command in validation_commands(root):
        display = " ".join(command)
        try:
            result = run_command(root, command)
        except subprocess.TimeoutExpired:
            block_with_reason(f"Stop validation timed out while running `{display}`. Inspect and rerun validation.")
            return 0

        if result.returncode != 0:
            output = tail((result.stdout or "") + (result.stderr or ""))
            block_with_reason(
                f"Stop validation failed: `{display}` exited with {result.returncode}. "
                f"Fix the failure before finalizing.\n\n{output}"
            )
            return 0

    sys.stdout.write("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
