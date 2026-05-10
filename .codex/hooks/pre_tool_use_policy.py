#!/usr/bin/env python3
"""Block destructive Bash commands before Codex executes them."""

from __future__ import annotations

from policy import command_from_payload, destructive_reason, read_hook_input, write_json


def main() -> int:
    payload = read_hook_input()
    reason = destructive_reason(command_from_payload(payload))
    if reason:
        write_json(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": reason,
                }
            }
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
