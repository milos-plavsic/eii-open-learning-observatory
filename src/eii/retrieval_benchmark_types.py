"""Immutable records for native retrieval benchmark evaluation."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from .retrieval import RetrievalFixture


@dataclass(frozen=True, slots=True)
class RetrievalBenchmarkCase:
    """A retrieval fixture with stable benchmark identity and grouping metadata."""

    query_id: str
    fixture: RetrievalFixture
    query_language: str | None = None
    target_language: str | None = None
    stratum: str | None = None
    cluster_id: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.query_id, str) or not self.query_id.strip():
            raise ValueError("benchmark query ID must be non-empty text")
        for field_name in ("query_language", "target_language", "stratum", "cluster_id"):
            value = getattr(self, field_name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"benchmark {field_name} must be non-empty text when provided")


@dataclass(frozen=True, slots=True)
class RetrievalMetricValues:
    """Per-query or macro-averaged binary-relevance metrics at declared cutoffs."""

    recall_at_k: tuple[tuple[int, float], ...]
    precision_at_k: tuple[tuple[int, float], ...]
    hit_rate_at_k: tuple[tuple[int, float], ...]
    mean_reciprocal_rank: float
    ndcg_at_k: tuple[tuple[int, float], ...]


@dataclass(frozen=True, slots=True)
class RetrievalQueryResult:
    """Retrieval evidence and metrics for one benchmark query."""

    query_id: str
    query_hash: str
    query_language: str | None
    target_language: str
    stratum: str | None
    cluster_id: str | None
    activity_id: str | None
    relevant_block_ids: tuple[str, ...]
    ranked_block_ids: tuple[str, ...]
    ranked_block_hashes: tuple[str, ...]
    ranked_scores: tuple[float | None, ...]
    metrics: RetrievalMetricValues
    query_plan: Mapping[str, object] | None


@dataclass(frozen=True, slots=True)
class RetrievalDetailedEvaluation:
    """Detailed per-query results plus the macro-average for one fixed run."""

    course_release_id: str
    course_release_hash: str
    cutoffs: tuple[int, ...]
    max_depth: int
    retriever_configuration: Mapping[str, object]
    aggregate_metrics: RetrievalMetricValues
    per_query: tuple[RetrievalQueryResult, ...]


@dataclass(frozen=True, slots=True)
class RetrievalRankMovement:
    """A judged-relevant block's 1-based rank before and after evaluation."""

    block_id: str
    control_rank: int | None
    treatment_rank: int | None


@dataclass(frozen=True, slots=True)
class RetrievalQueryComparison:
    """Metric-specific paired changes for one stable query ID."""

    query_id: str
    control: RetrievalQueryResult
    treatment: RetrievalQueryResult
    lost_relevant_block_ids_at_k: tuple[tuple[int, tuple[str, ...]], ...]
    gained_relevant_block_ids_at_k: tuple[tuple[int, tuple[str, ...]], ...]
    first_relevant_rank_control: int | None
    first_relevant_rank_treatment: int | None
    rank_movements: tuple[RetrievalRankMovement, ...]
    metric_delta: RetrievalMetricValues
    glossary_expansion_fired_control: bool | None
    glossary_expansion_fired_treatment: bool | None


@dataclass(frozen=True, slots=True)
class RetrievalComparison:
    """Paired comparison of two evaluations over identical benchmark inputs."""

    control: RetrievalDetailedEvaluation
    treatment: RetrievalDetailedEvaluation
    per_query: tuple[RetrievalQueryComparison, ...]
    aggregate_delta: RetrievalMetricValues


@dataclass(frozen=True, slots=True)
class RetrievalAblationResult:
    """Canonical expansion-off/on runs and their paired comparison."""

    expansion_off: RetrievalDetailedEvaluation
    expansion_on: RetrievalDetailedEvaluation
    comparison: RetrievalComparison
