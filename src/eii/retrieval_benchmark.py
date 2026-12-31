"""Native detailed retrieval evaluation and paired glossary-ablation reporting."""

from __future__ import annotations

import math
from collections.abc import Mapping
from hashlib import sha256
from typing import cast

from .domain import CourseRelease, content_hash, freeze_json
from .glossary import Glossary
from .retrieval import BM25Retriever, EvaluationConfigurableRetriever, Retriever
from .retrieval_benchmark_metrics import (
    aggregate_metrics,
    expansion_fired,
    first_relevant_rank,
    language_retriever,
    metric_values,
    normalize_cutoffs,
    subtract_metrics,
    validate_cases,
)
from .retrieval_benchmark_types import (
    RetrievalAblationResult,
    RetrievalBenchmarkCase,
    RetrievalComparison,
    RetrievalDetailedEvaluation,
    RetrievalMetricValues,
    RetrievalQueryComparison,
    RetrievalQueryResult,
    RetrievalRankMovement,
)

__all__ = [
    "RetrievalAblationResult",
    "RetrievalBenchmarkCase",
    "RetrievalComparison",
    "RetrievalDetailedEvaluation",
    "RetrievalMetricValues",
    "RetrievalQueryComparison",
    "RetrievalQueryResult",
    "RetrievalRankMovement",
    "compare_retrieval_evaluations",
    "evaluate_retriever_detailed",
    "run_glossary_ablation",
]


def _retriever_configuration(
    retriever: Retriever, cases: tuple[RetrievalBenchmarkCase, ...]
) -> Mapping[str, object]:
    if isinstance(retriever, BM25Retriever):
        glossary = retriever.glossary
        configuration: dict[str, object] = {
            "algorithm": "bm25",
            "k1": retriever.k1,
            "b": retriever.b,
            "cache_size": retriever.cache_size,
            "query_language": retriever.query_language,
            "query_language_overrides": tuple(
                sorted({case.query_language for case in cases if case.query_language is not None})
            ),
            "expansion_weight": retriever.expansion_weight,
            "glossary_id": glossary.id if glossary is not None else None,
            "glossary_version": glossary.version if glossary is not None else None,
            "glossary_hash": content_hash(glossary) if glossary is not None else None,
        }
    else:
        configuration_provider = getattr(retriever, "evaluation_configuration", None)
        if not callable(configuration_provider):
            raise ValueError(
                "custom retrievers must implement evaluation_configuration() "
                "to support reproducible detailed evaluations"
            )
        parameters = cast(EvaluationConfigurableRetriever, retriever).evaluation_configuration()
        if not isinstance(parameters, Mapping):
            raise TypeError("custom retriever evaluation_configuration() must return a mapping")
        retriever_type = f"{type(retriever).__module__}.{type(retriever).__qualname__}"
        configuration = {
            "algorithm": "custom",
            "retriever_type": retriever_type,
            "parameters": parameters,
        }
    return cast(Mapping[str, object], freeze_json(configuration))


def _comparison_configuration(configuration: Mapping[str, object]) -> Mapping[str, object]:
    """Ignore only glossary identity when comparing paired BM25 ablation arms."""
    if configuration.get("algorithm") == "bm25":
        return {
            key: value
            for key, value in configuration.items()
            if key not in {"glossary_id", "glossary_version", "glossary_hash"}
        }
    return configuration


def _validate_paired_configuration(
    control: RetrievalDetailedEvaluation, treatment: RetrievalDetailedEvaluation
) -> None:
    if _comparison_configuration(control.retriever_configuration) != _comparison_configuration(
        treatment.retriever_configuration
    ):
        raise ValueError("paired retrieval evaluations have incompatible retriever configurations")


def evaluate_retriever_detailed(
    retriever: Retriever,
    course: CourseRelease,
    cases: tuple[RetrievalBenchmarkCase, ...],
    *,
    cutoffs: tuple[int, ...] = (1, 3, 5),
    max_depth: int | None = None,
) -> RetrievalDetailedEvaluation:
    """Evaluate once to max_depth and preserve every query's ranked evidence.

    Metrics use binary relevance from frozen expected_block_ids judgments. MRR
    is measured to max_depth; Recall, precision, hit rate and nDCG are reported
    at each declared cutoff. Language-specific BM25 instances avoid shared-state
    mutation when evaluating mixed-language benchmark cases.
    """
    normalized_cutoffs, depth = normalize_cutoffs(cutoffs, max_depth)
    validate_cases(course, cases)
    retriever_configuration = _retriever_configuration(retriever, cases)
    language_cache: dict[str, BM25Retriever] = {}
    query_results: list[RetrievalQueryResult] = []
    known_block_hashes = {block.id: block.hash for block in course.blocks}
    known_block_ids = set(known_block_hashes)
    for case in cases:
        active_retriever = language_retriever(retriever, case.query_language, language_cache)
        retrieved = active_retriever.retrieve(
            course,
            case.fixture.query,
            limit=depth,
            activity_id=case.fixture.activity_id,
        )
        if len(retrieved) > depth:
            raise ValueError("retriever returned more results than the configured max_depth")
        ranked_ids = tuple(result.block_id for result in retrieved)
        if len(ranked_ids) != len(set(ranked_ids)):
            raise ValueError("retriever returned duplicate block IDs")
        if any(block_id not in known_block_ids for block_id in ranked_ids):
            raise ValueError("retriever returned a block outside the evaluated course release")
        if any(result.block_hash != known_block_hashes[result.block_id] for result in retrieved):
            raise ValueError(
                "retriever returned a block hash that does not match the course release"
            )
        ranked_scores = tuple(result.score for result in retrieved)
        if any(
            score is not None
            and (
                isinstance(score, bool)
                or not isinstance(score, (int, float))
                or not math.isfinite(score)
            )
            for score in ranked_scores
        ):
            raise ValueError("retriever returned a non-finite or invalid ranking score")
        query_plan: Mapping[str, object] | None = None
        effective_query_language = case.query_language
        if isinstance(active_retriever, BM25Retriever):
            plan = active_retriever.query_plan(course, case.fixture.query)
            query_plan = cast(Mapping[str, object], freeze_json(plan))
            if effective_query_language is None:
                effective_query_language = active_retriever.query_language
        relevant = case.fixture.expected_block_ids
        query_results.append(
            RetrievalQueryResult(
                query_id=case.query_id,
                query_hash=sha256(case.fixture.query.encode("utf-8")).hexdigest(),
                query_language=effective_query_language,
                target_language=case.target_language or course.language,
                stratum=case.stratum,
                cluster_id=case.cluster_id,
                activity_id=case.fixture.activity_id,
                relevant_block_ids=tuple(sorted(relevant)),
                ranked_block_ids=ranked_ids,
                ranked_block_hashes=tuple(result.block_hash for result in retrieved),
                ranked_scores=ranked_scores,
                metrics=metric_values(ranked_ids, relevant, normalized_cutoffs),
                query_plan=query_plan,
            )
        )
    per_query = tuple(query_results)
    return RetrievalDetailedEvaluation(
        course_release_id=course.id,
        course_release_hash=course.hash,
        cutoffs=normalized_cutoffs,
        max_depth=depth,
        retriever_configuration=retriever_configuration,
        aggregate_metrics=aggregate_metrics(per_query),
        per_query=per_query,
    )


def compare_retrieval_evaluations(
    control: RetrievalDetailedEvaluation,
    treatment: RetrievalDetailedEvaluation,
) -> RetrievalComparison:
    """Pair evaluations by query ID and reject query-set, label or metadata drift."""
    if (
        control.course_release_id != treatment.course_release_id
        or control.course_release_hash != treatment.course_release_hash
    ):
        raise ValueError("paired retrieval evaluations must use the same course release")
    if control.cutoffs != treatment.cutoffs or control.max_depth != treatment.max_depth:
        raise ValueError("paired retrieval evaluations must use identical cutoffs and max_depth")
    control_by_id = {result.query_id: result for result in control.per_query}
    treatment_by_id = {result.query_id: result for result in treatment.per_query}
    if set(control_by_id) != set(treatment_by_id):
        raise ValueError("paired retrieval evaluations have different query ID sets")
    query_comparisons: list[RetrievalQueryComparison] = []
    for before in control.per_query:
        after = treatment_by_id[before.query_id]
        if before.relevant_block_ids != after.relevant_block_ids:
            raise ValueError(f"relevance judgments differ for query {before.query_id}")
        if (
            before.query_hash != after.query_hash
            or before.query_language != after.query_language
            or before.target_language != after.target_language
            or before.stratum != after.stratum
            or before.cluster_id != after.cluster_id
            or before.activity_id != after.activity_id
        ):
            raise ValueError(f"benchmark query metadata differs for query {before.query_id}")
        relevant = set(before.relevant_block_ids)
        lost = []
        gained = []
        for cutoff in control.cutoffs:
            before_relevant = set(before.ranked_block_ids[:cutoff]) & relevant
            after_relevant = set(after.ranked_block_ids[:cutoff]) & relevant
            lost.append((cutoff, tuple(sorted(before_relevant - after_relevant))))
            gained.append((cutoff, tuple(sorted(after_relevant - before_relevant))))
        before_ranks = {
            block_id: rank for rank, block_id in enumerate(before.ranked_block_ids, start=1)
        }
        after_ranks = {
            block_id: rank for rank, block_id in enumerate(after.ranked_block_ids, start=1)
        }
        movements = tuple(
            RetrievalRankMovement(block_id, before_ranks.get(block_id), after_ranks.get(block_id))
            for block_id in sorted(relevant)
            if before_ranks.get(block_id) != after_ranks.get(block_id)
        )
        query_comparisons.append(
            RetrievalQueryComparison(
                query_id=before.query_id,
                control=before,
                treatment=after,
                lost_relevant_block_ids_at_k=tuple(lost),
                gained_relevant_block_ids_at_k=tuple(gained),
                first_relevant_rank_control=first_relevant_rank(
                    before.ranked_block_ids, before.relevant_block_ids
                ),
                first_relevant_rank_treatment=first_relevant_rank(
                    after.ranked_block_ids, after.relevant_block_ids
                ),
                rank_movements=movements,
                metric_delta=subtract_metrics(before.metrics, after.metrics),
                glossary_expansion_fired_control=expansion_fired(before),
                glossary_expansion_fired_treatment=expansion_fired(after),
            )
        )
    _validate_paired_configuration(control, treatment)
    per_query = tuple(query_comparisons)
    return RetrievalComparison(
        control=control,
        treatment=treatment,
        per_query=per_query,
        aggregate_delta=subtract_metrics(control.aggregate_metrics, treatment.aggregate_metrics),
    )


def run_glossary_ablation(
    course: CourseRelease,
    cases: tuple[RetrievalBenchmarkCase, ...],
    glossary: Glossary,
    *,
    k1: float = 1.2,
    b: float = 0.75,
    cache_size: int = 8,
    expansion_weight: float = 0.35,
    cutoffs: tuple[int, ...] = (1, 3, 5),
    max_depth: int | None = None,
) -> RetrievalAblationResult:
    """Run matched BM25 control and glossary-expansion arms over identical inputs."""
    expansion_off_retriever = BM25Retriever(
        k1=k1, b=b, cache_size=cache_size, expansion_weight=expansion_weight
    )
    expansion_on_retriever = BM25Retriever(
        k1=k1,
        b=b,
        cache_size=cache_size,
        glossary=glossary,
        expansion_weight=expansion_weight,
    )
    expansion_off = evaluate_retriever_detailed(
        expansion_off_retriever, course, cases, cutoffs=cutoffs, max_depth=max_depth
    )
    expansion_on = evaluate_retriever_detailed(
        expansion_on_retriever, course, cases, cutoffs=cutoffs, max_depth=max_depth
    )
    comparison = compare_retrieval_evaluations(expansion_off, expansion_on)
    return RetrievalAblationResult(expansion_off, expansion_on, comparison)
