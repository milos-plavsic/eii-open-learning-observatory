"""Regression tests for GitHub Actions superseded-run selection."""

from __future__ import annotations

import unittest

from tools.ci_run_cleanup import is_superseded_run


class SupersededRunTests(unittest.TestCase):
    target_repository = "milos-plavsic/eii-open-learning-observatory"
    target_branch = "feature/val-008-native-paired-evaluation"
    target_sha = "b" * 40
    current_run_id = 200

    def make_run(self, run_id: int, **overrides: object) -> dict[str, object]:
        run: dict[str, object] = {
            "id": run_id,
            "path": ".github/workflows/ci.yml",
            "event": "pull_request",
            "head_repository": {"full_name": self.target_repository},
            "head_branch": self.target_branch,
            "head_sha": "a" * 40,
            "status": "queued",
        }
        run.update(overrides)
        return run

    def should_cancel(self, run: dict[str, object]) -> bool:
        return is_superseded_run(
            run,
            target_repository=self.target_repository,
            target_branch=self.target_branch,
            target_sha=self.target_sha,
            current_run_id=self.current_run_id,
        )

    def test_older_same_repository_run_is_eligible(self):
        self.assertTrue(self.should_cancel(self.make_run(self.current_run_id - 1)))

    def test_newer_same_repository_run_is_preserved(self):
        self.assertFalse(self.should_cancel(self.make_run(self.current_run_id + 1)))

    def test_current_run_is_preserved(self):
        self.assertFalse(self.should_cancel(self.make_run(self.current_run_id)))

    def test_same_head_sha_is_preserved(self):
        self.assertFalse(self.should_cancel(self.make_run(199, head_sha=self.target_sha)))

    def test_older_push_run_with_stale_sha_is_preserved(self):
        self.assertFalse(self.should_cancel(self.make_run(199, event="push")))

    def test_older_push_run_with_matching_sha_is_preserved(self):
        self.assertFalse(
            self.should_cancel(
                self.make_run(199, event="push", head_sha=self.target_sha)
            )
        )

    def test_same_named_branch_from_another_fork_is_preserved(self):
        other_fork = {"full_name": "another-contributor/eii-open-learning-observatory"}
        self.assertFalse(self.should_cancel(self.make_run(199, head_repository=other_fork)))

    def test_missing_source_repository_is_preserved(self):
        self.assertFalse(self.should_cancel(self.make_run(199, head_repository=None)))

    def test_completed_run_is_preserved(self):
        self.assertFalse(self.should_cancel(self.make_run(199, status="completed")))

    def test_invalid_current_run_id_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "positive integer"):
            is_superseded_run(
                self.make_run(199),
                target_repository=self.target_repository,
                target_branch=self.target_branch,
                target_sha=self.target_sha,
                current_run_id=True,
            )


if __name__ == "__main__":
    unittest.main()
