from __future__ import annotations

import math
import unittest

from eii.retrieval_benchmark_statistics import (
    BootstrapConfig,
    bootstrap_retrieval_comparison,
    random53_randbelow,
    type7_quantile,
)
from eii.retrieval_benchmark_types import (
    RetrievalComparison,
    RetrievalDetailedEvaluation,
    RetrievalMetricValues,
    RetrievalQueryComparison,
    RetrievalQueryResult,
    RetrievalRankMovement,
)


def metric_values(score: float) -> RetrievalMetricValues:
    return RetrievalMetricValues(
        recall_at_k=((1, score),),
        precision_at_k=((1, score),),
        hit_rate_at_k=((1, float(score > 0)),),
        mean_reciprocal_rank=score,
        ndcg_at_k=((1, score),),
    )


def subtract_metrics(
    before: RetrievalMetricValues, after: RetrievalMetricValues
) -> RetrievalMetricValues:
    def subtract(
        left: tuple[tuple[int, float], ...], right: tuple[tuple[int, float], ...]
    ) -> tuple[tuple[int, float], ...]:
        return tuple((k, new - old) for (k, old), (_, new) in zip(left, right, strict=True))

    return RetrievalMetricValues(
        recall_at_k=subtract(before.recall_at_k, after.recall_at_k),
        precision_at_k=subtract(before.precision_at_k, after.precision_at_k),
        hit_rate_at_k=subtract(before.hit_rate_at_k, after.hit_rate_at_k),
        mean_reciprocal_rank=after.mean_reciprocal_rank - before.mean_reciprocal_rank,
        ndcg_at_k=subtract(before.ndcg_at_k, after.ndcg_at_k),
    )


def aggregate(rows: tuple[RetrievalQueryResult, ...]) -> RetrievalMetricValues:
    count = len(rows)
    first = rows[0].metrics

    def average(field: str) -> tuple[tuple[int, float], ...]:
        values = getattr(first, field)
        return tuple(
            (cutoff, sum(getattr(row.metrics, field)[index][1] for row in rows) / count)
            for index, (cutoff, _) in enumerate(values)
        )

    return RetrievalMetricValues(
        recall_at_k=average("recall_at_k"),
        precision_at_k=average("precision_at_k"),
        hit_rate_at_k=average("hit_rate_at_k"),
        mean_reciprocal_rank=sum(row.metrics.mean_reciprocal_rank for row in rows) / count,
        ndcg_at_k=average("ndcg_at_k"),
    )


def make_comparison(
    rows: tuple[tuple[str, float, float, str, str, str], ...],
) -> RetrievalComparison:
    control_rows = tuple(
        RetrievalQueryResult(
            query_id=query_id,
            query_hash=f"hash-{query_id}",
            query_language=language,
            target_language=language,
            stratum=stratum,
            cluster_id=cluster,
            activity_id=None,
            relevant_block_ids=("A",),
            ranked_block_ids=("A",),
            ranked_block_hashes=("hash-A",),
            ranked_scores=(1.0,),
            metrics=metric_values(control),
            query_plan=None,
        )
        for query_id, control, _treatment, stratum, cluster, language in rows
    )
    treatment_rows = tuple(
        RetrievalQueryResult(
            query_id=query_id,
            query_hash=f"hash-{query_id}",
            query_language=language,
            target_language=language,
            stratum=stratum,
            cluster_id=cluster,
            activity_id=None,
            relevant_block_ids=("A",),
            ranked_block_ids=("A",),
            ranked_block_hashes=("hash-A",),
            ranked_scores=(1.0,),
            metrics=metric_values(treatment),
            query_plan=None,
        )
        for query_id, _control, treatment, stratum, cluster, language in rows
    )
    per_query = tuple(
        RetrievalQueryComparison(
            query_id=before.query_id,
            control=before,
            treatment=after,
            lost_relevant_block_ids_at_k=((1, ()),),
            gained_relevant_block_ids_at_k=((1, ()),),
            first_relevant_rank_control=1,
            first_relevant_rank_treatment=1,
            rank_movements=(RetrievalRankMovement("A", 1, 1),),
            metric_delta=subtract_metrics(before.metrics, after.metrics),
            glossary_expansion_fired_control=False,
            glossary_expansion_fired_treatment=False,
        )
        for before, after in zip(control_rows, treatment_rows, strict=True)
    )
    control_metrics = aggregate(control_rows)
    treatment_metrics = aggregate(treatment_rows)
    return RetrievalComparison(
        control=RetrievalDetailedEvaluation(
            "course",
            "course-hash",
            (1,),
            1,
            {"algorithm": "synthetic"},
            control_metrics,
            control_rows,
        ),
        treatment=RetrievalDetailedEvaluation(
            "course",
            "course-hash",
            (1,),
            1,
            {"algorithm": "synthetic"},
            treatment_metrics,
            treatment_rows,
        ),
        per_query=per_query,
        aggregate_delta=subtract_metrics(control_metrics, treatment_metrics),
    )


class BootstrapStatisticsTests(unittest.TestCase):
    def test_type7_and_strict_random53_boundary(self) -> None:
        self.assertAlmostEqual(type7_quantile([-0.5, 0.0, 0.0, 0.5], 0.025), -0.4625)
        total = 1 << 53
        limit = (total // 3) * 3
        values = iter((limit / total, (limit - 1) / total))
        self.assertEqual(random53_randbelow(3, lambda: next(values)), (limit - 1) % 3)

    def test_invalid_configuration_and_random_inputs_rejected(self) -> None:
        for values in (
            (True, 10_000, 7, False),
            (0.0, 10_000, 7, False),
            (1.0, 10_000, 7, False),
            (0.95, 100, 7, False),
        ):
            with self.subTest(values=values), self.assertRaises(ValueError):
                BootstrapConfig(*values)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            random53_randbelow(3, lambda: 1.0)
        with self.assertRaises(ValueError):
            type7_quantile([math.nan], 0.5)

    def test_paired_bootstrap_is_deterministic_and_non_confirmatory(self) -> None:
        comparison = make_comparison(
            (
                ("q1", 0.25, 0.75, "sr", "c1", "sr"),
                ("q2", 0.75, 0.25, "sr", "c2", "sr"),
                ("q3", 0.5, 0.5, "en", "c3", "en"),
                ("q4", 0.5, 0.5, "en", "c4", "en"),
            )
        )
        config = BootstrapConfig(0.95, 250, 20261231, exploratory=True)
        first = bootstrap_retrieval_comparison(comparison, config)
        self.assertEqual(first, bootstrap_retrieval_comparison(comparison, config))
        self.assertEqual(first.query_count, 4)
        self.assertEqual(first.independent_cluster_count, 4)
        self.assertFalse(first.confirmatory_eligible)
        self.assertTrue(first.confirmatory_blockers)
        recall = next(metric for metric in first.metrics if metric.metric == "recall@1")
        self.assertEqual(recall.paired_difference.estimate, 0.0)

    def test_identical_arms_have_exact_zero_delta_interval(self) -> None:
        comparison = make_comparison(
            (
                ("q1", 0.25, 0.25, "sr", "c1", "sr"),
                ("q2", 0.75, 0.75, "sr", "c2", "sr"),
            )
        )
        report = bootstrap_retrieval_comparison(
            comparison, BootstrapConfig(0.95, 100, 9, exploratory=True)
        )
        for metric in report.metrics:
            self.assertEqual(metric.paired_difference.estimate, 0.0)
            self.assertEqual(metric.paired_difference.lower, 0.0)
            self.assertEqual(metric.paired_difference.upper, 0.0)

    def test_cross_stratum_cluster_preserved_as_one_unit(self) -> None:
        comparison = make_comparison(
            (
                ("sr1", 0.2, 0.8, "sr", "family1", "sr"),
                ("en1", 0.2, 0.8, "en", "family1", "en"),
                ("sr2", 0.6, 0.4, "sr", "family2", "sr"),
                ("en2", 0.6, 0.4, "en", "family2", "en"),
            )
        )
        report = bootstrap_retrieval_comparison(
            comparison, BootstrapConfig(0.95, 100, 2027, exploratory=True)
        )
        self.assertEqual(report.independent_cluster_count, 2)
        self.assertEqual(report.groups[0].membership_signature, ("en", "sr"))
        self.assertFalse(report.confirmatory_eligible)

    def test_single_cluster_signature_is_rejected(self) -> None:
        comparison = make_comparison(
            (
                ("sr", 0.2, 0.8, "sr", "family", "sr"),
                ("en", 0.2, 0.8, "en", "family", "en"),
            )
        )
        with self.assertRaisesRegex(ValueError, "fewer than two"):
            bootstrap_retrieval_comparison(
                comparison, BootstrapConfig(0.95, 100, 1, exploratory=True)
            )


if __name__ == "__main__":
    unittest.main()
