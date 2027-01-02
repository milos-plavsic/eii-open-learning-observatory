"""Paired-query validation and whole-cluster sampling helpers."""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Mapping
from typing import Literal

from .retrieval_benchmark_statistics_types import (
    _Cluster,
    _Query,
    BootstrapConfig,
    Signature,
    _UNSTRATIFIED,
)
from .retrieval_benchmark_types import RetrievalComparison, RetrievalMetricValues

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
