"""Exploratory paired cluster-bootstrap intervals for retrieval comparisons.

This is an initial Phase 3A engineering slice, not a confirmatory VAL-008
analysis. It consumes frozen RetrievalComparison records and never reruns retrieval.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from random import Random
from typing import Literal

from .retrieval_benchmark_types import RetrievalComparison, RetrievalMetricValues

RNG_ALGORITHM = "python-mt19937-random53-randbelow-v1"
QUANTILE_METHOD = "type-7"
MIN_CONFIRMATORY_REPLICATES = 10_000
_UNSTRATIFIED = "__unstratified__"
Signature = tuple[str, ...]


@dataclass(frozen=True, slots=True)
class BootstrapConfig:
    """Immutable paired-bootstrap configuration."""

    confidence_level: float
    replicates: int
    seed: int
    exploratory: bool = False

    def __post_init__(self) -> None:
        if (
            isinstance(self.confidence_level, bool)
            or not isinstance(self.confidence_level, (int, float))
            or not math.isfinite(self.confidence_level)
            or not 0 < self.confidence_level < 1
        ):
            raise ValueError("confidence_level must be finite and strictly between zero and one")
        if not isinstance(self.replicates, int) or isinstance(self.replicates, bool):
            raise ValueError("replicates must be an integer")
        if self.replicates < 2:
            raise ValueError("replicates must be at least two")
        if not isinstance(self.seed, int) or isinstance(self.seed, bool) or self.seed < 0:
            raise ValueError("an explicit non-negative integer seed is required")
        if not isinstance(self.exploratory, bool):
            raise ValueError("exploratory must be a boolean")
        if self.replicates < MIN_CONFIRMATORY_REPLICATES and not self.exploratory:
            raise ValueError(
                f"confirmatory settings require at least {MIN_CONFIRMATORY_REPLICATES} replicates"
            )


@dataclass(frozen=True, slots=True)
class ConfidenceInterval:
    estimate: float
    lower: float
    upper: float


@dataclass(frozen=True, slots=True)
class BootstrapMetricResult:
    metric: str
    control: ConfidenceInterval
    treatment: ConfidenceInterval
    paired_difference: ConfidenceInterval


@dataclass(frozen=True, slots=True)
class BootstrapGroupSummary:
    membership_signature: Signature
    cluster_count: int
    adequacy_tier: str


@dataclass(frozen=True, slots=True)
class BootstrapReport:
    input_hash: str
    confidence_level: float
    replicates: int
    seed: int
    rng_algorithm: str
    quantile_method: str
    query_count: int
    independent_cluster_count: int
    stratum_weights: tuple[tuple[str, float], ...]
    signature_group_shares: tuple[tuple[Signature, str, float], ...]
    groups: tuple[BootstrapGroupSummary, ...]
    metrics: tuple[BootstrapMetricResult, ...]
    confirmatory_eligible: bool
    confirmatory_blockers: tuple[str, ...]
    warnings: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class _Query:
    query_id: str
    cluster_id: str | None
    stratum: str
    control: Mapping[str, float]
    treatment: Mapping[str, float]
    query_hash: str
    query_language: str | None
    target_language: str
    activity_id: str | None
    relevant_block_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class _Cluster:
    key: str
    queries: tuple[_Query, ...]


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


def _metric_map(metrics: RetrievalMetricValues, max_depth: int) -> dict[str, float]:
    values: dict[str, float] = {}
    for name, entries in (
        ("recall", metrics.recall_at_k),
        ("precision", metrics.precision_at_k),
        ("hit_rate", metrics.hit_rate_at_k),
        ("ndcg", metrics.ndcg_at_k),
    ):
        for cutoff, value in entries:
            values[f"{name}@{cutoff}"] = value
    values[f"mrr@{max_depth}"] = metrics.mean_reciprocal_rank
    return values


def _validated_queries(comparison: RetrievalComparison) -> tuple[_Query, ...]:
    control = comparison.control
    treatment = comparison.treatment
    if control.course_release_id != treatment.course_release_id:
        raise ValueError("paired evaluations must use the same course release ID")
    if control.course_release_hash != treatment.course_release_hash:
        raise ValueError("paired evaluations must use the same course release hash")
    if control.cutoffs != treatment.cutoffs or control.max_depth != treatment.max_depth:
        raise ValueError("paired evaluations must use identical cutoffs and max_depth")
    if not comparison.per_query:
        raise ValueError("bootstrap requires at least one paired query")

    control_by_id = {item.query_id: item for item in control.per_query}
    treatment_by_id = {item.query_id: item for item in treatment.per_query}
    if len(control_by_id) != len(control.per_query) or len(treatment_by_id) != len(
        treatment.per_query
    ):
        raise ValueError("query IDs must be unique in both paired arms")
    if set(control_by_id) != set(treatment_by_id):
        raise ValueError("paired evaluations have different query ID sets")

    queries: list[_Query] = []
    seen: set[str] = set()
    for pair in comparison.per_query:
        if pair.query_id in seen:
            raise ValueError("paired comparison contains duplicate query IDs")
        seen.add(pair.query_id)
        before = control_by_id.get(pair.query_id)
        after = treatment_by_id.get(pair.query_id)
        if before is None or after is None:
            raise ValueError("paired comparison query set does not match its evaluations")
        if pair.control.query_id != pair.query_id or pair.treatment.query_id != pair.query_id:
            raise ValueError("paired query comparison has inconsistent query identity")
        if before != pair.control or after != pair.treatment:
            raise ValueError("paired query comparison does not match evaluation evidence")
        if (
            pair.control.query_hash != pair.treatment.query_hash
            or pair.control.query_language != pair.treatment.query_language
            or pair.control.target_language != pair.treatment.target_language
            or pair.control.stratum != pair.treatment.stratum
            or pair.control.cluster_id != pair.treatment.cluster_id
            or pair.control.activity_id != pair.treatment.activity_id
            or pair.control.relevant_block_ids != pair.treatment.relevant_block_ids
        ):
            raise ValueError(f"paired query metadata or judgments differ for {pair.query_id}")

        for metrics in (pair.control.metrics, pair.treatment.metrics, pair.metric_delta):
            cutoff_sets = (
                tuple(k for k, _ in metrics.recall_at_k),
                tuple(k for k, _ in metrics.precision_at_k),
                tuple(k for k, _ in metrics.hit_rate_at_k),
                tuple(k for k, _ in metrics.ndcg_at_k),
            )
            if any(cutoffs != control.cutoffs for cutoffs in cutoff_sets):
                raise ValueError("paired metric cutoffs do not match evaluation configuration")

        control_values = _metric_map(pair.control.metrics, control.max_depth)
        treatment_values = _metric_map(pair.treatment.metrics, treatment.max_depth)
        delta_values = _metric_map(pair.metric_delta, control.max_depth)
        if any(
            not math.isclose(
                delta_values[key],
                treatment_values[key] - control_values[key],
                rel_tol=0.0,
                abs_tol=1e-12,
            )
            for key in control_values
        ):
            raise ValueError("paired metric delta does not equal treatment minus control")
        for value in (*control_values.values(), *treatment_values.values()):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or not 0 <= value <= 1
            ):
                raise ValueError("bootstrap metrics must be finite values between zero and one")

        queries.append(
            _Query(
                query_id=pair.query_id,
                cluster_id=pair.control.cluster_id,
                stratum=pair.control.stratum or _UNSTRATIFIED,
                control=control_values,
                treatment=treatment_values,
                query_hash=pair.control.query_hash,
                query_language=pair.control.query_language,
                target_language=pair.control.target_language,
                activity_id=pair.control.activity_id,
                relevant_block_ids=pair.control.relevant_block_ids,
            )
        )

    if seen != set(control_by_id):
        raise ValueError("paired comparison omits one or more evaluation queries")
    return tuple(sorted(queries, key=lambda item: item.query_id))


def _group_clusters(
    queries: tuple[_Query, ...],
) -> dict[Signature, tuple[_Cluster, ...]]:
    cluster_queries: dict[str, list[_Query]] = {}
    for query in queries:
        key = (
            f"query:{query.query_id}" if query.cluster_id is None else f"cluster:{query.cluster_id}"
        )
        cluster_queries.setdefault(key, []).append(query)

    grouped: dict[Signature, list[_Cluster]] = {}
    for key, members in cluster_queries.items():
        signature = tuple(sorted({query.stratum for query in members}))
        grouped.setdefault(signature, []).append(
            _Cluster(key, tuple(sorted(members, key=lambda query: query.query_id)))
        )

    result: dict[Signature, tuple[_Cluster, ...]] = {}
    for signature, clusters in sorted(grouped.items()):
        ordered = tuple(sorted(clusters, key=lambda cluster: cluster.key))
        if len(ordered) < 2:
            raise ValueError(
                "membership-signature group has fewer than two independent clusters; "
                "confirmatory cluster inference is non-estimable"
            )
        result[signature] = ordered
    return result


def _weights(
    groups: Mapping[Signature, tuple[_Cluster, ...]],
) -> tuple[tuple[tuple[str, float], ...], tuple[tuple[Signature, str, float], ...]]:
    stratum_counts: Counter[str] = Counter()
    signature_counts: Counter[tuple[Signature, str]] = Counter()
    total = 0
    for signature, clusters in groups.items():
        for cluster in clusters:
            for query in cluster.queries:
                stratum_counts[query.stratum] += 1
                signature_counts[(signature, query.stratum)] += 1
                total += 1
    stratum_weights = tuple(
        (stratum, count / total) for stratum, count in sorted(stratum_counts.items())
    )
    signature_shares = tuple(
        (signature, stratum, count / stratum_counts[stratum])
        for (signature, stratum), count in sorted(signature_counts.items())
    )
    return stratum_weights, signature_shares


def _estimate(
    groups: Mapping[Signature, tuple[_Cluster, ...]],
    multiplicities: Mapping[str, int],
    stratum_weights: tuple[tuple[str, float], ...],
    signature_shares: tuple[tuple[Signature, str, float], ...],
    metric: str,
    arm: Literal["control", "treatment"],
) -> float:
    shares = {(signature, stratum): share for signature, stratum, share in signature_shares}
    result = 0.0
    for stratum, stratum_weight in stratum_weights:
        mixture = 0.0
        for signature, clusters in groups.items():
            if stratum not in signature:
                continue
            weighted_total = 0.0
            query_total = 0
            for cluster in clusters:
                multiplicity = multiplicities.get(cluster.key, 0)
                for query in cluster.queries:
                    if query.stratum == stratum:
                        values = query.control if arm == "control" else query.treatment
                        weighted_total += multiplicity * values[metric]
                        query_total += multiplicity
            if query_total == 0:
                raise ValueError(
                    f"bootstrap replicate omitted signature/stratum cell {(signature, stratum)!r}"
                )
            mixture += shares[(signature, stratum)] * weighted_total / query_total
        result += stratum_weight * mixture
    return result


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


__all__ = [
    "MIN_CONFIRMATORY_REPLICATES",
    "QUANTILE_METHOD",
    "RNG_ALGORITHM",
    "BootstrapConfig",
    "BootstrapGroupSummary",
    "BootstrapMetricResult",
    "BootstrapReport",
    "ConfidenceInterval",
    "bootstrap_retrieval_comparison",
    "random53_randbelow",
    "type7_quantile",
]
