"""Paired cluster-bootstrap engine for native retrieval comparisons."""

from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from random import Random
from typing import Callable

from .retrieval_benchmark_statistics_sampling import (
    _estimate,
    _group_clusters,
    _validated_queries,
    _weights,
)
from .retrieval_benchmark_statistics_types import (
    MIN_CONFIRMATORY_REPLICATES,
    QUANTILE_METHOD,
    RNG_ALGORITHM,
    BootstrapConfig,
    BootstrapGroupSummary,
    BootstrapMetricResult,
    BootstrapReport,
    ConfidenceInterval,
    _Cluster,
    _Query,
)
from .retrieval_benchmark_types import RetrievalComparison

def type7_quantile(values: tuple[float, ...] | list[float], probability: float) -> float:
    """Return the Hyndman-Fan type-7 sample quantile."""
    if not values:
        raise ValueError("quantile requires at least one value")
    if (
        isinstance(probability, bool)
        or not isinstance(probability, (int, float))
        or not math.isfinite(probability)
        or not 0 <= probability <= 1
    ):
        raise ValueError("probability must be finite and between zero and one")
    if any(
        isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
        for value in values
    ):
        raise ValueError("quantile values must all be finite numbers")
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    fraction = position - lower
    return ordered[lower] + fraction * (ordered[upper] - ordered[lower])


def random53_randbelow(n: int, random_value: Callable[[], float]) -> int:
    """Unbiased range(n) draw using Python random()'s 53-bit output.

    Accept only u < limit. In particular, u == limit is rejected.
    """
    total = 1 << 53
    if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= total:
        raise ValueError("n must be an integer between one and 2^53")
    if not callable(random_value):
        raise ValueError("random_value must be callable")
    limit = (total // n) * n
    while True:
        value = random_value()
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or not 0 <= value < 1
        ):
            raise ValueError("random source must return a finite number in [0, 1)")
        draw = math.floor(value * total)
        if draw < limit:
            return draw % n

def _interval(estimate: float, draws: list[float], confidence_level: float) -> ConfidenceInterval:
    alpha = (1 - confidence_level) / 2
    return ConfidenceInterval(
        estimate,
        type7_quantile(draws, alpha),
        type7_quantile(draws, 1 - alpha),
    )


def _input_hash(
    comparison: RetrievalComparison,
    queries: tuple[_Query, ...],
    config: BootstrapConfig,
) -> str:
    control = {item.query_id: item for item in comparison.control.per_query}
    treatment = {item.query_id: item for item in comparison.treatment.per_query}
    payload = {
        "course_release_id": comparison.control.course_release_id,
        "course_release_hash": comparison.control.course_release_hash,
        "cutoffs": comparison.control.cutoffs,
        "max_depth": comparison.control.max_depth,
        "control_configuration": comparison.control.retriever_configuration,
        "treatment_configuration": comparison.treatment.retriever_configuration,
        "config": {
            "confidence_level": config.confidence_level,
            "replicates": config.replicates,
            "seed": config.seed,
            "exploratory": config.exploratory,
        },
        "queries": [
            {
                "query_id": query.query_id,
                "cluster_id": query.cluster_id,
                "stratum": query.stratum,
                "query_hash": query.query_hash,
                "query_language": query.query_language,
                "target_language": query.target_language,
                "activity_id": query.activity_id,
                "relevant_block_ids": query.relevant_block_ids,
                "control_metrics": query.control,
                "treatment_metrics": query.treatment,
                "control_ranked_ids": control[query.query_id].ranked_block_ids,
                "treatment_ranked_ids": treatment[query.query_id].ranked_block_ids,
                "control_ranked_hashes": control[query.query_id].ranked_block_hashes,
                "treatment_ranked_hashes": treatment[query.query_id].ranked_block_hashes,
                "control_ranked_scores": control[query.query_id].ranked_scores,
                "treatment_ranked_scores": treatment[query.query_id].ranked_scores,
            }
            for query in queries
        ],
    }
    encoded = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()

def bootstrap_retrieval_comparison(
    comparison: RetrievalComparison,
    config: BootstrapConfig,
) -> BootstrapReport:
    """Calculate paired exploratory intervals without rerunning retrieval.

    Whole clusters are resampled within matching membership-signature groups;
    a single draw multiplicity is shared across all query strata and both arms.
    Confirmatory eligibility is deliberately always false in this initial slice.
    """
    queries = _validated_queries(comparison)
    groups = _group_clusters(queries)
    stratum_weights, signature_shares = _weights(groups)
    metric_keys = tuple(sorted(queries[0].control))
    original = {cluster.key: 1 for clusters in groups.values() for cluster in clusters}
    point_control = {
        metric: _estimate(groups, original, stratum_weights, signature_shares, metric, "control")
        for metric in metric_keys
    }
    point_treatment = {
        metric: _estimate(groups, original, stratum_weights, signature_shares, metric, "treatment")
        for metric in metric_keys
    }

    rng = Random(config.seed)
    control_draws: dict[str, list[float]] = {metric: [] for metric in metric_keys}
    treatment_draws: dict[str, list[float]] = {metric: [] for metric in metric_keys}
    delta_draws: dict[str, list[float]] = {metric: [] for metric in metric_keys}
    for _ in range(config.replicates):
        multiplicities: Counter[str] = Counter()
        for clusters in groups.values():
            for _ in range(len(clusters)):
                index = random53_randbelow(len(clusters), rng.random)
                multiplicities[clusters[index].key] += 1
        for metric in metric_keys:
            control_value = _estimate(
                groups, multiplicities, stratum_weights, signature_shares, metric, "control"
            )
            treatment_value = _estimate(
                groups, multiplicities, stratum_weights, signature_shares, metric, "treatment"
            )
            control_draws[metric].append(control_value)
            treatment_draws[metric].append(treatment_value)
            delta_draws[metric].append(treatment_value - control_value)

    results = tuple(
        BootstrapMetricResult(
            metric,
            _interval(point_control[metric], control_draws[metric], config.confidence_level),
            _interval(point_treatment[metric], treatment_draws[metric], config.confidence_level),
            _interval(
                point_treatment[metric] - point_control[metric],
                delta_draws[metric],
                config.confidence_level,
            ),
        )
        for metric in metric_keys
    )
    summaries = []
    warnings = []
    for signature, clusters in groups.items():
        count = len(clusters)
        if count < 10:
            tier = "exploratory_only"
            warnings.append(f"signature {signature!r} has {count} clusters; exploratory only")
        elif count < 20:
            tier = "restricted_pending_simulation_validation"
            warnings.append(f"signature {signature!r} has {count} clusters; restricted")
        else:
            tier = "eligible_for_simulation_review"
        summaries.append(BootstrapGroupSummary(signature, count, tier))

    blockers = (
        "legacy comparisons do not distinguish judged-negative from unjudged qrels or bind qrels identity/coverage",
        "no frozen eligible-frame, SRSWOR selection-probability or planned-versus-realized signature evidence is supplied",
        "the preregistered S01-S24 simulation coverage study has not been implemented and reviewed",
        "external human-label validity, adjudication and course-level rights/privacy approvals are separate gates",
    )
    return BootstrapReport(
        input_hash=_input_hash(comparison, queries, config),
        confidence_level=config.confidence_level,
        replicates=config.replicates,
        seed=config.seed,
        rng_algorithm=RNG_ALGORITHM,
        quantile_method=QUANTILE_METHOD,
        query_count=len(queries),
        independent_cluster_count=sum(len(clusters) for clusters in groups.values()),
        stratum_weights=stratum_weights,
        signature_group_shares=signature_shares,
        groups=tuple(summaries),
        metrics=results,
        confirmatory_eligible=False,
        confirmatory_blockers=blockers,
        warnings=tuple(warnings),
    )
