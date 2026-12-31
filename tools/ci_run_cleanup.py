"""Pure predicate for safely identifying superseded GitHub Actions runs."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def is_superseded_run(
    run: Mapping[str, Any],
    *,
    target_repository: str,
    target_branch: str,
    target_sha: str,
    current_run_id: int,
) -> bool:
    """Return true only for an older active PR run on this exact source branch.

    Push-triggered runs are independent branch-validation runs and are never
    selected by PR cleanup, even when their SHA is stale. GitHub Actions run
    IDs are monotonically increasing within a repository. The strict
    less-than guard also prevents delayed cleanup from cancelling a newer
    pull-request run, even when that run has a different head SHA.
    """
    if (
        not isinstance(current_run_id, int)
        or isinstance(current_run_id, bool)
        or current_run_id <= 0
    ):
        raise ValueError("current_run_id must be a positive integer")

    run_id = run.get("id")
    if not isinstance(run_id, int) or isinstance(run_id, bool):
        return False

    head_repository = run.get("head_repository")
    if not isinstance(head_repository, Mapping):
        return False

    return (
        run_id < current_run_id
        and run.get("path") == ".github/workflows/ci.yml"
        and run.get("event") == "pull_request"
        and head_repository.get("full_name") == target_repository
        and run.get("head_branch") == target_branch
        and run.get("head_sha") != target_sha
        and run.get("status") in {"queued", "in_progress"}
    )
