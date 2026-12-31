"""Validation and metric helpers shared by the native retrieval benchmark."""

from __future__ import annotations

import math

from .domain import CourseRelease
from .retrieval import BM25Retriever, Retriever
from .retrieval_benchmark_types import (
    RetrievalBenchmarkCase,
    RetrievalMetricValues,
    RetrievalQueryResult,
)


def normalize_cutoffs(
    cutoffs: tuple[int, ...], max_depth: int | None
) -> tuple[tuple[int, ...], int]:
    if not cutoffs:
        raise ValueError("retrieval evaluation requires at least one cutoff")
    if any(
        not isinstance(cutoff, int)
        or isinstance(cutoff, bool)
        or cutoff < 1
        or cutoff > 100
        for cutoff in cutoffs
    ):
        raise ValueError("retrieval cutoffs must be integers between 1 and 100")
    if len(set(cutoffs)) != len(cutoffs):
        raise ValueError("retrieval cutoffs must be unique")
    normalized = tuple(sorted(cutoffs))
    depth = normalized[-1] if max_depth is None else max_depth
    if not isinstance(depth, int) or isinstance(depth, bool) or not 1 <= depth <= 100:
        raise ValueError("retrieval max_depth must be an integer between 1 and 100")
    if normalized[-1] > depth:
        raise ValueError("every retrieval cutoff must be at or below max_depth")
    return normalized, depth


def validate_cases(course: CourseRelease, cases: tuple[RetrievalBenchmarkCase, ...]) -> None:
    if not cases:
        raise ValueError("retrieval benchmark requires at least one query")
    query_ids = tuple(case.query_id for case in cases)
    if len(query_ids) != len(set(query_ids)):
        raise ValueError("retrieval benchmark query IDs must be unique")
    known_block_ids = {block.id for block in course.blocks}
    for case in cases:
        if not case.fixture.query.strip():
            raise ValueError("retrieval benchmark queries must be non-empty")
        if case.target_language is not None and case.target_language != course.language:
            raise ValueError("benchmark target_language must match the course release language")
        if not case.fixture.expected_block_ids:
            raise ValueError("retrieval benchmark judgments must include relevant block IDs")
        if not case.fixture.expected_block_ids <= known_block_ids:
            raise ValueError("retrieval benchmark judgment references an unknown block")


def language_retriever(
    retriever: Retriever,
    query_language: str | None,
    language_cache: dict[str, BM25Retriever],
) -> Retriever:
    if query_language is None:
        return retriever
    if not isinstance(retriever, BM25Retriever):
        raise ValueError("per-query language selection requires BM25Retriever")
    if query_language not in language_cache:
        language_cache[query_language] = BM25Retriever(
            k1=retriever.k1,
            b=retriever.b,
            cache_size=retriever.cache_size,
            glossary=retriever.glossary,
            query_language=query_language,
            expansion_weight=retriever.expansion_weight,
        )
    return language_cache[query_language]


def metric_values(
    ranked_block_ids: tuple[str, ...],
    relevant_block_ids: frozenset[str],
    cutoffs: tuple[int, ...],
) -> RetrievalMetricValues:
    recalls = []
    precisions = []
    hit_rates = []
    normalized_gains = []
    for cutoff in cutoffs:
        ranked_at_k = ranked_block_ids[:cutoff]
        relevant_count = sum(block_id in relevant_block_ids for block_id in ranked_at_k)
        recalls.append((cutoff, relevant_count / len(relevant_block_ids)))
        precisions.append((cutoff, relevant_count / cutoff))
        hit_rates.append((cutoff, float(relevant_count > 0)))
        discounted_gain = sum(
            1 / math.log2(rank + 1)
            for rank, block_id in enumerate(ranked_at_k, start=1)
            if block_id in relevant_block_ids
        )
        ideal_count = min(cutoff, len(relevant_block_ids))
        ideal_gain = sum(1 / math.log2(rank + 1) for rank in range(1, ideal_count + 1))
        normalized_gains.append((cutoff, discounted_gain / ideal_gain))
    first_relevant_rank = next(
        (
            rank
            for rank, block_id in enumerate(ranked_block_ids, start=1)
            if block_id in relevant_block_ids
        ),
        None,
    )
    reciprocal_rank = 1 / first_relevant_rank if first_relevant_rank is not None else 0.0
    return RetrievalMetricValues(
        tuple(recalls),
        tuple(precisions),
        tuple(hit_rates),
        reciprocal_rank,
        tuple(normalized_gains),
    )


def aggregate_metrics(
    per_query: tuple[RetrievalQueryResult, ...],
) -> RetrievalMetricValues:
    count = len(per_query)
    first = per_query[0].metrics
    return RetrievalMetricValues(
        tuple(
            (cutoff, sum(query.metrics.recall_at_k[index][1] for query in per_query) / count)
            for index, (cutoff, _) in enumerate(first.recall_at_k)
        ),
        tuple(
            (cutoff, sum(query.metrics.precision_at_k[index][1] for query in per_query) / count)
            for index, (cutoff, _) in enumerate(first.precision_at_k)
        ),
        tuple(
            (cutoff, sum(query.metrics.hit_rate_at_k[index][1] for query in per_query) / count)
            for index, (cutoff, _) in enumerate(first.hit_rate_at_k)
        ),
        sum(query.metrics.mean_reciprocal_rank for query in per_query) / count,
        tuple(
            (cutoff, sum(query.metrics.ndcg_at_k[index][1] for query in per_query) / count)
            for index, (cutoff, _) in enumerate(first.ndcg_at_k)
        ),
    )


def subtract_metrics(
    control: RetrievalMetricValues, treatment: RetrievalMetricValues
) -> RetrievalMetricValues:
    return RetrievalMetricValues(
        tuple(
            (control_cutoff, treatment_value - control_value)
            for (control_cutoff, control_value), (_, treatment_value) in zip(
                control.recall_at_k, treatment.recall_at_k, strict=True
            )
        ),
        tuple(
            (control_cutoff, treatment_value - control_value)
            for (control_cutoff, control_value), (_, treatment_value) in zip(
                control.precision_at_k, treatment.precision_at_k, strict=True
            )
        ),
        tuple(
            (control_cutoff, treatment_value - control_value)
            for (control_cutoff, control_value), (_, treatment_value) in zip(
                control.hit_rate_at_k, treatment.hit_rate_at_k, strict=True
            )
        ),
        treatment.mean_reciprocal_rank - control.mean_reciprocal_rank,
        tuple(
            (control_cutoff, treatment_value - control_value)
            for (control_cutoff, control_value), (_, treatment_value) in zip(
                control.ndcg_at_k, treatment.ndcg_at_k, strict=True
            )
        ),
    )


def first_relevant_rank(
    ranked_block_ids: tuple[str, ...], relevant_block_ids: tuple[str, ...]
) -> int | None:
    relevant = set(relevant_block_ids)
    return next(
        (
            rank
            for rank, block_id in enumerate(ranked_block_ids, start=1)
            if block_id in relevant
        ),
        None,
    )


def expansion_fired(result: RetrievalQueryResult) -> bool | None:
    if result.query_plan is None:
        return None
    return bool(result.query_plan.get("glossary_matches"))
