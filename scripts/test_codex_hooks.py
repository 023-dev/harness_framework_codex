"""Regression tests for repo-local Codex lifecycle hooks."""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HOOKS_DIR = ROOT / ".codex" / "hooks"


def run_hook(script_name: str, payload: dict, cwd: Path = ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["python3", str(HOOKS_DIR / script_name)],
        input=json.dumps(payload),
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=10,
    )


def parse_stdout(result: subprocess.CompletedProcess[str]) -> dict:
    if not result.stdout.strip():
        return {}
    return json.loads(result.stdout)


class TestPreToolUsePolicy(unittest.TestCase):
    def test_blocks_destructive_bash_command(self) -> None:
        result = run_hook(
            "pre_tool_use_policy.py",
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Bash",
                "tool_input": {"command": "rm -rf /tmp/example"},
            },
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        body = parse_stdout(result)
        output = body["hookSpecificOutput"]
        self.assertEqual(output["hookEventName"], "PreToolUse")
        self.assertEqual(output["permissionDecision"], "deny")
        self.assertIn("rm -rf", output["permissionDecisionReason"])

    def test_allows_non_destructive_bash_command(self) -> None:
        result = run_hook(
            "pre_tool_use_policy.py",
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Bash",
                "tool_input": {"command": "python3 -m compileall scripts"},
            },
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(parse_stdout(result), {})


class TestPermissionRequestPolicy(unittest.TestCase):
    def test_denies_destructive_approval_request(self) -> None:
        result = run_hook(
            "permission_request_policy.py",
            {
                "hook_event_name": "PermissionRequest",
                "tool_name": "Bash",
                "tool_input": {"command": "git reset --hard HEAD"},
            },
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        body = parse_stdout(result)
        output = body["hookSpecificOutput"]
        self.assertEqual(output["hookEventName"], "PermissionRequest")
        self.assertEqual(output["decision"]["behavior"], "deny")
        self.assertIn("git reset --hard", output["decision"]["message"])


class TestTddGuard(unittest.TestCase):
    def test_blocks_production_patch_without_test_change(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".codex").mkdir()
            result = run_hook(
                "tdd_guard.py",
                {
                    "hook_event_name": "PreToolUse",
                    "tool_name": "apply_patch",
                    "cwd": str(root),
                    "tool_input": {
                        "command": "\n".join(
                            [
                                "*** Begin Patch",
                                "*** Update File: scripts/app.py",
                                "@@",
                                "-old",
                                "+new",
                                "*** End Patch",
                            ]
                        )
                    },
                },
                cwd=root,
            )

        self.assertEqual(result.returncode, 0, result.stderr)
        body = parse_stdout(result)
        output = body["hookSpecificOutput"]
        self.assertEqual(output["hookEventName"], "PreToolUse")
        self.assertEqual(output["permissionDecision"], "deny")
        self.assertIn("TDD guard blocked", output["permissionDecisionReason"])
        self.assertIn("scripts/app.py", output["permissionDecisionReason"])

    def test_allows_patch_with_test_change(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".codex").mkdir()
            result = run_hook(
                "tdd_guard.py",
                {
                    "hook_event_name": "PreToolUse",
                    "tool_name": "apply_patch",
                    "cwd": str(root),
                    "tool_input": {
                        "command": "\n".join(
                            [
                                "*** Begin Patch",
                                "*** Update File: scripts/app.py",
                                "@@",
                                "-old",
                                "+new",
                                "*** Update File: scripts/test_app.py",
                                "@@",
                                "-old",
                                "+new",
                                "*** End Patch",
                            ]
                        )
                    },
                },
                cwd=root,
            )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(parse_stdout(result), {})

    def test_allows_docs_only_patch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".codex").mkdir()
            result = run_hook(
                "tdd_guard.py",
                {
                    "hook_event_name": "PreToolUse",
                    "tool_name": "apply_patch",
                    "cwd": str(root),
                    "tool_input": {
                        "command": "\n".join(
                            [
                                "*** Begin Patch",
                                "*** Update File: docs/ADR.md",
                                "@@",
                                "-old",
                                "+new",
                                "*** End Patch",
                            ]
                        )
                    },
                },
                cwd=root,
            )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(parse_stdout(result), {})


class TestStopValidate(unittest.TestCase):
    def test_stop_validate_returns_json_on_success(self) -> None:
        result = run_hook(
            "stop_validate.py",
            {
                "hook_event_name": "Stop",
                "cwd": str(ROOT),
                "stop_hook_active": True,
            },
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(parse_stdout(result), {})


class TestGitPreCommitHook(unittest.TestCase):
    def test_pre_commit_hook_runs_quality_gate(self) -> None:
        hook = ROOT / ".githooks" / "pre-commit"
        self.assertTrue(hook.exists())
        self.assertIn("scripts/pre_commit_checks.py", hook.read_text(encoding="utf-8"))

    def test_install_script_sets_hooks_path(self) -> None:
        installer = ROOT / "scripts" / "install-git-hooks.sh"
        content = installer.read_text(encoding="utf-8")
        self.assertIn("git config core.hooksPath .githooks", content)
        self.assertIn("chmod +x .githooks/pre-commit", content)


if __name__ == "__main__":
    unittest.main(verbosity=2)
