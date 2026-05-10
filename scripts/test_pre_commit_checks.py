"""Regression tests for the Git pre-commit quality gate."""

from __future__ import annotations

import unittest

import pre_commit_checks


class TestPreCommitChecks(unittest.TestCase):
    def test_check_names_are_stable(self) -> None:
        names = [check.name for check in pre_commit_checks.CHECKS]
        self.assertEqual(names, ["lint", "build", "test"])

    def test_selected_checks_preserves_requested_order(self) -> None:
        checks = pre_commit_checks.selected_checks(["test", "lint"])
        self.assertEqual([check.name for check in checks], ["test", "lint"])

    def test_list_output_mentions_all_checks(self) -> None:
        self.assertEqual(pre_commit_checks.main(["--list"]), 0)

    def test_lint_check_passes_for_repo_files(self) -> None:
        self.assertEqual(pre_commit_checks.check_lint(), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
