#!/usr/bin/env python3
"""Require a test change before production code edits."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from policy import command_from_payload, read_hook_input, write_json


SOURCE_SUFFIXES = {
    ".c",
    ".cc",
    ".cpp",
    ".cs",
    ".go",
    ".h",
    ".hpp",
    ".java",
    ".js",
    ".jsx",
    ".kt",
    ".php",
    ".py",
    ".rb",
    ".rs",
    ".sql",
    ".swift",
    ".ts",
    ".tsx",
}

TEST_DIR_NAMES = {"__tests__", "spec", "specs", "test", "tests"}


def project_root(payload: dict) -> Path:
    cwd = Path(payload.get("cwd") or os.getcwd()).resolve()
    current = cwd
    while True:
        if (current / ".codex").is_dir():
            return current
        if current.parent == current:
            return cwd
        current = current.parent


def parse_patch_paths(patch: str) -> list[tuple[str, str]]:
    changes: list[tuple[str, str]] = []
    prefixes = (
        ("*** Add File: ", "add"),
        ("*** Update File: ", "update"),
        ("*** Delete File: ", "delete"),
        ("*** Move to: ", "move"),
    )
    for line in patch.splitlines():
        for prefix, operation in prefixes:
            if line.startswith(prefix):
                path = line[len(prefix) :].strip()
                if path:
                    changes.append((operation, path))
                break
    return changes


def is_test_path(path: str) -> bool:
    normalized = path.replace("\\", "/")
    parts = [part.lower() for part in normalized.split("/") if part]
    if any(part in TEST_DIR_NAMES for part in parts):
        return True

    name = Path(normalized).name.lower()
    stem = Path(name).stem
    return (
        name.startswith("test_")
        or stem.endswith("_test")
        or stem.endswith("_tests")
        or ".test." in name
        or ".spec." in name
    )


def is_source_path(path: str) -> bool:
    if is_test_path(path):
        return False
    return Path(path).suffix.lower() in SOURCE_SUFFIXES


def production_paths(changes: list[tuple[str, str]]) -> list[str]:
    paths = {path for _, path in changes if is_source_path(path)}
    return sorted(paths)


def patch_updates_tests(changes: list[tuple[str, str]]) -> bool:
    return any(operation != "delete" and is_test_path(path) for operation, path in changes)


def run_git(root: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
        timeout=5,
    )


def parse_git_name_status(stdout: str) -> list[str]:
    paths: list[str] = []
    for line in stdout.splitlines():
        if not line.strip():
            continue
        fields = line.split("\t")
        if len(fields) >= 2:
            paths.append(fields[-1])
    return paths


def parse_git_porcelain(stdout: str) -> list[str]:
    paths: list[str] = []
    for line in stdout.splitlines():
        if len(line) < 4:
            continue
        status = line[:2]
        if "D" in status:
            continue
        path = line[3:]
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        paths.append(path)
    return paths


def changed_test_paths(root: Path) -> list[str]:
    inside = run_git(root, ["rev-parse", "--is-inside-work-tree"])
    if inside.returncode != 0:
        return []

    has_head = run_git(root, ["rev-parse", "--verify", "HEAD"])
    if has_head.returncode == 0:
        diff = run_git(root, ["diff", "--name-status", "--diff-filter=ACMRTUXB", "HEAD", "--"])
        paths = parse_git_name_status(diff.stdout) if diff.returncode == 0 else []
    else:
        status = run_git(root, ["status", "--porcelain", "--untracked-files=all"])
        paths = parse_git_porcelain(status.stdout) if status.returncode == 0 else []
    return sorted(path for path in paths if is_test_path(path))


def deny(reason: str) -> None:
    write_json(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        }
    )


def main() -> int:
    payload = read_hook_input()
    if payload.get("tool_name") != "apply_patch":
        return 0

    changes = parse_patch_paths(command_from_payload(payload))
    touched_production = production_paths(changes)
    if not touched_production:
        return 0

    if patch_updates_tests(changes):
        return 0

    existing_tests = changed_test_paths(project_root(payload))
    if existing_tests:
        return 0

    display_paths = ", ".join(touched_production[:5])
    if len(touched_production) > 5:
        display_paths += f", ... ({len(touched_production)} files)"
    deny(
        "TDD guard blocked production code edits without a test change. "
        "Add or update a test first, or include a test file in the same patch. "
        f"Production files: {display_paths}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
