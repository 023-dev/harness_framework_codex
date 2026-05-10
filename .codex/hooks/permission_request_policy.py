#!/usr/bin/env python3
"""Deny approval requests for commands that violate repository policy."""

from __future__ import annotations

from policy import command_from_payload, destructive_reason, read_hook_input, write_json


def main() -> int:
    payload = read_hook_input()
    reason = destructive_reason(command_from_payload(payload))
    if reason:
        write_json(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PermissionRequest",
                    "decision": {
                        "behavior": "deny",
                        "message": reason,
                    },
                }
            }
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
