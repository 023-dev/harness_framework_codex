#!/usr/bin/env python3
"""Run repository quality gates for the Git pre-commit hook."""

from __future__ import annotations

import argparse
import ast
import importlib.util
import json
import os
import subprocess
import sys
import tomllib
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Check:
    name: str
    description: str
    run: Callable[[], int]


def iter_python_files() -> Iterable[Path]:
    for base in (ROOT / "scripts", ROOT / ".codex" / "hooks"):
        if not base.exists():
            continue
        for path in sorted(base.rglob("*.py")):
            if "__pycache__" not in path.parts:
                yield path


def validate_python_syntax() -> None:
    for path in iter_python_files():
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def validate_project_config() -> None:
    json.loads((ROOT / ".codex" / "hooks.json").read_text(encoding="utf-8"))
    with (ROOT / ".codex" / "config.toml").open("rb") as f:
        config = tomllib.load(f)
    if config.get("features", {}).get("codex_hooks") is not True:
        raise AssertionError(".codex/config.toml must set features.codex_hooks = true")


def run_subprocess(command: list[str], *, label: str) -> int:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    print(f"\n== {label} ==")
    print("$ " + " ".join(command))
    result = subprocess.run(command, cwd=ROOT, env=env)
    return result.returncode


def check_lint() -> int:
    print("\n== lint ==")
    validate_project_config()
    validate_python_syntax()
    print("ok: JSON/TOML config and Python syntax")
    return 0


def check_build() -> int:
    for command, label in (
        ([sys.executable, "scripts/execute.py", "--help"], "build: executor CLI"),
        (["codex", "exec", "--help"], "build: Codex exec CLI"),
    ):
        code = run_subprocess(command, label=label)
        if code != 0:
            return code
    return 0


def check_test() -> int:
    test_commands = [
        ([sys.executable, "scripts/test_codex_hooks.py"], "test: Codex hooks"),
        ([sys.executable, "scripts/test_pre_commit_checks.py"], "test: pre-commit checks"),
    ]
    for command, label in test_commands:
        code = run_subprocess(command, label=label)
        if code != 0:
            return code

    if importlib.util.find_spec("pytest") is None:
        print("\n== test: executor pytest suite ==")
        print("skip: pytest is not installed for this Python; install pytest to run scripts/test_execute.py")
        return 0

    return run_subprocess(
        [sys.executable, "-m", "pytest", "scripts/test_execute.py"],
        label="test: executor pytest suite",
    )


CHECKS = (
    Check("lint", "validate config files and Python syntax", check_lint),
    Check("build", "smoke-test executable CLIs", check_build),
    Check("test", "run hook tests and available executor tests", check_test),
)


def selected_checks(names: list[str]) -> tuple[Check, ...]:
    if not names:
        return CHECKS
    by_name = {check.name: check for check in CHECKS}
    return tuple(by_name[name] for name in names)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--only",
        action="append",
        choices=[check.name for check in CHECKS],
        default=[],
        help="Run only the named check. Can be passed multiple times.",
    )
    parser.add_argument("--list", action="store_true", help="List available checks and exit.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    if args.list:
        for check in CHECKS:
            print(f"{check.name}: {check.description}")
        return 0

    for check in selected_checks(args.only):
        try:
            code = check.run()
        except Exception as exc:
            print(f"\n{check.name} failed: {exc}", file=sys.stderr)
            return 1
        if code != 0:
            print(f"\n{check.name} failed with exit code {code}", file=sys.stderr)
            return code

    print("\npre-commit checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
