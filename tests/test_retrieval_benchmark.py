import math
import unittest

from eii.domain import ContentBlock, CourseRelease, SourceLocator, UnitKind
from eii.glossary import Glossary, Term
from eii.retrieval import BM25Retriever, RetrievalFixture
from eii.retrieval_benchmark import (
    RetrievalBenchmarkCase,
    compare_retrieval_evaluations,
    evaluate_retriever_detailed,
    run_glossary_ablation,
)
from eii.safety_types import RetrievedEvidence


class SyntheticRetriever:
    """Return authored rankings without invoking a retrieval algorithm."""

    def __init__(
        self,
        rankings: dict[str, tuple[str, ...]],
        *,
        configuration: dict[str, object] | None = None,
    ) -> None:
        self.rankings = rankings
        self.configuration = (
            {"implementation": "synthetic-fixture-v1"} if configuration is None else configuration
        )

    def evaluation_configuration(self) -> dict[str, object]:
        return dict(self.configuration)

    def retrieve(
        self,
        course: CourseRelease,
        query: str,
        *,
        limit: int = 4,
        activity_id: str | None = None,
    ) -> tuple[RetrievedEvidence, ...]:
        del activity_id
        block_hashes = {block.id: block.hash for block in course.blocks}
        return tuple(
            RetrievedEvidence(
                block_id,
                block_hashes.get(block_id, f"sha256:{block_id}"),
                block_id,
                float(limit - rank),
            )
            for rank, block_id in enumerate(self.rankings.get(query, ()), start=1)
        )


def make_course(
    block_ids: tuple[str, ...], *, release_id: str = "synthetic-release", language: str = "en"
) -> CourseRelease:
    locator = SourceLocator("test", "synthetic", "lesson")
    blocks = tuple(
        ContentBlock(
            block_id,
            UnitKind.SECTION,
            "Petlja" if block_id == "serbian-loop" else block_id,
            (
                "Petlja ponavlja naredbe."
                if block_id == "serbian-loop"
                else f"Content for {block_id}."
            ),
            index,
            locator,
        )
        for index, block_id in enumerate(block_ids)
    )
    return CourseRelease(
        release_id,
        "synthetic-course",
        language,
        "1",
        "Synthetic course",
        blocks,
        locator,
    )


def make_case(
    query_id: str,
    query: str,
    relevant: tuple[str, ...],
    *,
    query_language: str | None = None,
    target_language: str | None = None,
    stratum: str | None = None,
    cluster_id: str | None = None,
    activity_id: str | None = None,
) -> RetrievalBenchmarkCase:
    return RetrievalBenchmarkCase(
        query_id,
        RetrievalFixture(query, frozenset(relevant), activity_id),
        query_language,
        target_language,
        stratum,
        cluster_id,
    )


class RetrievalBenchmarkTests(unittest.TestCase):
    def test_daniel_control_loss_gain_and_multiple_cutoffs(self):
        course = make_course(("A", "B"))
        cases = (
            make_case("control", "control", ("A",)),
            make_case("loss", "loss", ("A",)),
            make_case("gain", "gain", ("A",)),
        )
        control = evaluate_retriever_detailed(
            SyntheticRetriever({"control": ("A", "B"), "loss": ("A", "B"), "gain": ("B", "A")}),
            course,
            cases,
            cutoffs=(2, 1),
            max_depth=2,
        )
        treatment = evaluate_retriever_detailed(
            SyntheticRetriever({"control": ("A", "B"), "loss": ("B", "A"), "gain": ("A", "B")}),
            course,
            cases,
            cutoffs=(1, 2),
            max_depth=2,
        )

        self.assertEqual(control.cutoffs, (1, 2))
        self.assertEqual(control.aggregate_metrics.recall_at_k, ((1, 2 / 3), (2, 1.0)))
        self.assertAlmostEqual(control.aggregate_metrics.mean_reciprocal_rank, 5 / 6)
        self.assertAlmostEqual(control.aggregate_metrics.precision_at_k[0][1], 2 / 3)
        self.assertAlmostEqual(control.aggregate_metrics.hit_rate_at_k[0][1], 2 / 3)
        self.assertAlmostEqual(control.aggregate_metrics.ndcg_at_k[0][1], 2 / 3)
        self.assertAlmostEqual(
            control.aggregate_metrics.ndcg_at_k[1][1],
            (2 + 1 / math.log2(3)) / 3,
        )
        self.assertEqual(treatment.aggregate_metrics.recall_at_k, ((1, 2 / 3), (2, 1.0)))
        self.assertAlmostEqual(treatment.aggregate_metrics.mean_reciprocal_rank, 5 / 6)
        self.assertEqual(
            control.aggregate_metrics,
            treatment.aggregate_metrics,
        )

        comparison = compare_retrieval_evaluations(control, treatment)
        by_id = {item.query_id: item for item in comparison.per_query}
        self.assertEqual(
            by_id["loss"].lost_relevant_block_ids_at_k,
            ((1, ("A",)), (2, ())),
        )
        self.assertEqual(
            by_id["gain"].gained_relevant_block_ids_at_k,
            ((1, ("A",)), (2, ())),
        )
        self.assertEqual(
            by_id["loss"].rank_movements[0].control_rank,
            1,
        )
        self.assertEqual(by_id["loss"].rank_movements[0].treatment_rank, 2)
        self.assertEqual(by_id["gain"].first_relevant_rank_control, 2)
        self.assertEqual(by_id["gain"].first_relevant_rank_treatment, 1)
        self.assertAlmostEqual(by_id["loss"].metric_delta.mean_reciprocal_rank, -0.5)
        self.assertAlmostEqual(by_id["gain"].metric_delta.mean_reciprocal_rank, 0.5)
        self.assertAlmostEqual(comparison.aggregate_delta.mean_reciprocal_rank, 0.0)
        self.assertEqual(comparison.aggregate_delta.recall_at_k, ((1, 0.0), (2, 0.0)))
        self.assertEqual(comparison.aggregate_delta.precision_at_k, ((1, 0.0), (2, 0.0)))
        self.assertEqual(comparison.aggregate_delta.hit_rate_at_k, ((1, 0.0), (2, 0.0)))
        self.assertEqual(comparison.aggregate_delta.ndcg_at_k, ((1, 0.0), (2, 0.0)))
        for metric_name in (
            "recall_at_k",
            "precision_at_k",
            "hit_rate_at_k",
            "ndcg_at_k",
        ):
            control_values = getattr(comparison.control.aggregate_metrics, metric_name)
            treatment_values = getattr(comparison.treatment.aggregate_metrics, metric_name)
            deltas = [getattr(item.metric_delta, metric_name) for item in comparison.per_query]
            for index, (_, control_value) in enumerate(control_values):
                treatment_value = treatment_values[index][1]
                self.assertAlmostEqual(
                    sum(delta[index][1] for delta in deltas) / len(deltas),
                    treatment_value - control_value,
                )
        per_query_mrr_delta = sum(
            item.metric_delta.mean_reciprocal_rank for item in comparison.per_query
        ) / len(comparison.per_query)
        self.assertAlmostEqual(per_query_mrr_delta, comparison.aggregate_delta.mean_reciprocal_rank)
        self.assertIsNone(by_id["control"].glossary_expansion_fired_control)
        self.assertTrue(
            str(control.retriever_configuration["retriever_type"]).endswith(".SyntheticRetriever")
        )

    def test_mrr_ndcg_and_rank_movement_changes_are_metric_specific(self):
        course = make_course(("A", "B", "X"))
        case = make_case("q-rank", "rank movement", ("A", "B"))
        control = evaluate_retriever_detailed(
            SyntheticRetriever({"rank movement": ("A", "X", "B")}),
            course,
            (case,),
            cutoffs=(1, 3),
        )
        treatment = evaluate_retriever_detailed(
            SyntheticRetriever({"rank movement": ("X", "B", "A")}),
            course,
            (case,),
            cutoffs=(1, 3),
        )
        paired = compare_retrieval_evaluations(control, treatment).per_query[0]

        self.assertEqual(paired.control.metrics.recall_at_k, ((1, 0.5), (3, 1.0)))
        self.assertEqual(paired.treatment.metrics.recall_at_k, ((1, 0.0), (3, 1.0)))
        self.assertEqual(paired.first_relevant_rank_control, 1)
        self.assertEqual(paired.first_relevant_rank_treatment, 2)
        self.assertAlmostEqual(paired.metric_delta.mean_reciprocal_rank, -0.5)
        self.assertLess(paired.metric_delta.ndcg_at_k[1][1], 0.0)
        self.assertEqual(
            tuple(
                (move.block_id, move.control_rank, move.treatment_rank)
                for move in paired.rank_movements
            ),
            (("A", 1, 3), ("B", 3, 2)),
        )
        self.assertEqual(paired.lost_relevant_block_ids_at_k, ((1, ("A",)), (3, ())))

    def test_language_separation_and_glossary_ablation(self):
        course = make_course(("serbian-loop",), language="sr")
        glossary = Glossary(
            "programming",
            "1",
            (Term("programming.loop", {"en": ("loop",), "sr": ("petlja",)}, {}),),
        )
        cases = (
            make_case(
                "q-en",
                "loop",
                ("serbian-loop",),
                query_language="en",
                target_language="sr",
                stratum="en-to-sr",
            ),
            make_case(
                "q-sr",
                "loop",
                ("serbian-loop",),
                query_language="sr",
                target_language="sr",
                stratum="sr-to-sr",
            ),
            make_case(
                "q-en-followup",
                "loop",
                ("serbian-loop",),
                query_language="en",
                target_language="sr",
                stratum="en-to-sr",
            ),
        )
        result = run_glossary_ablation(
            course,
            cases,
            glossary,
            cutoffs=(1, 3),
            max_depth=3,
        )

        self.assertEqual(result.expansion_off.aggregate_metrics.recall_at_k[0], (1, 0.0))
        self.assertAlmostEqual(result.expansion_on.aggregate_metrics.recall_at_k[0][1], 2 / 3)
        by_id = {item.query_id: item for item in result.expansion_on.per_query}
        self.assertEqual(by_id["q-en"].ranked_block_ids, ("serbian-loop",))
        self.assertEqual(by_id["q-sr"].ranked_block_ids, ())
        self.assertEqual(by_id["q-en"].query_plan["source_language"], "en")
        self.assertEqual(by_id["q-sr"].query_plan["source_language"], "sr")
        self.assertTrue(result.comparison.per_query[0].glossary_expansion_fired_treatment)
        self.assertFalse(result.comparison.per_query[1].glossary_expansion_fired_treatment)
        self.assertEqual(result.expansion_on.per_query[0].stratum, "en-to-sr")
        self.assertEqual(result.expansion_on.per_query[1].stratum, "sr-to-sr")
        self.assertEqual(result.expansion_off.retriever_configuration["algorithm"], "bm25")
        self.assertIsNone(result.expansion_off.retriever_configuration["glossary_id"])
        self.assertEqual(result.expansion_on.retriever_configuration["glossary_id"], "programming")
        self.assertEqual(result.expansion_on.retriever_configuration["glossary_version"], "1")
        self.assertTrue(result.expansion_on.retriever_configuration["glossary_hash"])
        self.assertEqual(
            result.expansion_on.retriever_configuration["query_language_overrides"], ("en", "sr")
        )

    def test_rejects_empty_duplicate_and_invalid_benchmark_cases(self):
        course = make_course(("A", "B"))
        retriever = SyntheticRetriever({"q": ("A",)})
        with self.assertRaisesRegex(ValueError, "at least one query"):
            evaluate_retriever_detailed(retriever, course, ())
        case = make_case("q", "q", ("A",))
        with self.assertRaisesRegex(ValueError, "query IDs must be unique"):
            evaluate_retriever_detailed(retriever, course, (case, case))
        with self.assertRaisesRegex(ValueError, "must include relevant"):
            evaluate_retriever_detailed(retriever, course, (make_case("empty", "q", ()),))
        with self.assertRaisesRegex(ValueError, "queries must be non-empty"):
            evaluate_retriever_detailed(retriever, course, (make_case("blank", "  ", ("A",)),))
        with self.assertRaisesRegex(ValueError, "target_language must match"):
            evaluate_retriever_detailed(
                retriever,
                course,
                (make_case("wrong-target", "q", ("A",), target_language="sr"),),
            )
        with self.assertRaisesRegex(ValueError, "unknown block"):
            evaluate_retriever_detailed(
                retriever, course, (make_case("unknown", "q", ("missing",)),)
            )
        with self.assertRaisesRegex(ValueError, "query ID"):
            RetrievalBenchmarkCase(" ", RetrievalFixture("q", frozenset({"A"})))
        with self.assertRaisesRegex(ValueError, "query ID"):
            RetrievalBenchmarkCase(1, RetrievalFixture("q", frozenset({"A"})))  # type: ignore[arg-type]
        with self.assertRaisesRegex(ValueError, "query_language"):
            RetrievalBenchmarkCase("q", RetrievalFixture("q", frozenset({"A"})), query_language=" ")
        with self.assertRaisesRegex(ValueError, "stratum"):
            RetrievalBenchmarkCase("q", RetrievalFixture("q", frozenset({"A"})), stratum="")
        with self.assertRaisesRegex(ValueError, "target_language"):
            RetrievalBenchmarkCase(
                "q", RetrievalFixture("q", frozenset({"A"})), target_language=" "
            )
        with self.assertRaisesRegex(ValueError, "cluster_id"):
            RetrievalBenchmarkCase("q", RetrievalFixture("q", frozenset({"A"})), cluster_id=" ")
        with self.assertRaisesRegex(ValueError, "target_language"):
            RetrievalBenchmarkCase("q", RetrievalFixture("q", frozenset({"A"})), target_language=3)  # type: ignore[arg-type]

    def test_rejects_invalid_cutoffs_and_depths(self):
        course = make_course(("A",))
        case = make_case("q", "q", ("A",))
        retriever = SyntheticRetriever({"q": ("A",)})
        invalid = (
            ((), None, "at least one cutoff"),
            ((0,), None, "between 1 and 100"),
            ((101,), None, "between 1 and 100"),
            ((True,), None, "between 1 and 100"),
            ((1.5,), None, "between 1 and 100"),
            ((1, 1), None, "must be unique"),
            ((2,), 1, "at or below max_depth"),
            ((1,), 0, "max_depth"),
            ((1,), 101, "max_depth"),
            ((1,), True, "max_depth"),
            ((1,), 1.5, "max_depth"),
        )
        for cutoffs, depth, message in invalid:
            with self.subTest(cutoffs=cutoffs, depth=depth):
                with self.assertRaisesRegex(ValueError, message):
                    evaluate_retriever_detailed(
                        retriever, course, (case,), cutoffs=cutoffs, max_depth=depth
                    )

    def test_rejects_language_override_for_non_bm25_retrievers(self):
        course = make_course(("A",))
        case = make_case("q", "q", ("A",), query_language="en")
        with self.assertRaisesRegex(ValueError, "requires BM25Retriever"):
            evaluate_retriever_detailed(SyntheticRetriever({"q": ("A",)}), course, (case,))

    def test_rejects_invalid_retriever_output(self):
        course = make_course(("A", "B"))
        case = make_case("q", "q", ("A",))
        with self.assertRaisesRegex(ValueError, "more results"):
            evaluate_retriever_detailed(
                SyntheticRetriever({"q": ("A", "B")}), course, (case,), cutoffs=(1,), max_depth=1
            )
        with self.assertRaisesRegex(ValueError, "duplicate block IDs"):
            evaluate_retriever_detailed(SyntheticRetriever({"q": ("A", "A")}), course, (case,))
        with self.assertRaisesRegex(ValueError, "outside the evaluated course"):
            evaluate_retriever_detailed(SyntheticRetriever({"q": ("missing",)}), course, (case,))

        class WrongHashRetriever(SyntheticRetriever):
            def retrieve(self, course, query, *, limit=4, activity_id=None):
                del course, query, limit, activity_id
                return (RetrievedEvidence("A", "sha256:wrong", "A", 1.0),)

        with self.assertRaisesRegex(ValueError, "block hash"):
            evaluate_retriever_detailed(WrongHashRetriever({}), course, (case,))

        class NonFiniteScoreRetriever(SyntheticRetriever):
            def retrieve(self, course, query, *, limit=4, activity_id=None):
                del query, limit, activity_id
                return (RetrievedEvidence("A", course.blocks[0].hash, "A", float("nan")),)

        with self.assertRaisesRegex(ValueError, "non-finite or invalid ranking score"):
            evaluate_retriever_detailed(NonFiniteScoreRetriever({}), course, (case,))

    def test_rejects_query_set_judgment_query_and_metadata_drift(self):
        course = make_course(("A", "B"))
        base_case = make_case("q", "same query", ("A",), stratum="sr")
        base = evaluate_retriever_detailed(
            SyntheticRetriever({"same query": ("A",)}), course, (base_case,)
        )

        changed_id = evaluate_retriever_detailed(
            SyntheticRetriever({"same query": ("A",)}),
            course,
            (make_case("other", "same query", ("A",), stratum="sr"),),
        )
        with self.assertRaisesRegex(ValueError, "different query ID sets"):
            compare_retrieval_evaluations(base, changed_id)

        changed_labels = evaluate_retriever_detailed(
            SyntheticRetriever({"same query": ("B",)}),
            course,
            (make_case("q", "same query", ("B",), stratum="sr"),),
        )
        with self.assertRaisesRegex(ValueError, "relevance judgments differ"):
            compare_retrieval_evaluations(base, changed_labels)

        changed_query = evaluate_retriever_detailed(
            SyntheticRetriever({"edited query": ("A",)}),
            course,
            (make_case("q", "edited query", ("A",), stratum="sr"),),
        )
        with self.assertRaisesRegex(ValueError, "metadata differs"):
            compare_retrieval_evaluations(base, changed_query)

        changed_stratum = evaluate_retriever_detailed(
            SyntheticRetriever({"same query": ("A",)}),
            course,
            (make_case("q", "same query", ("A",), stratum="another"),),
        )
        with self.assertRaisesRegex(ValueError, "metadata differs"):
            compare_retrieval_evaluations(base, changed_stratum)

        metadata_variants = (
            make_case("q", "same query", ("A",), cluster_id="cluster-1"),
            make_case("q", "same query", ("A",), activity_id="activity-1"),
        )
        for variant in metadata_variants:
            with self.subTest(metadata=variant):
                changed = evaluate_retriever_detailed(
                    SyntheticRetriever({"same query": ("A",)}), course, (variant,)
                )
                with self.assertRaisesRegex(ValueError, "metadata differs"):
                    compare_retrieval_evaluations(base, changed)

        language_variant = evaluate_retriever_detailed(
            BM25Retriever(),
            course,
            (make_case("q", "same query", ("A",), query_language="en"),),
        )
        with self.assertRaisesRegex(ValueError, "metadata differs"):
            compare_retrieval_evaluations(base, language_variant)

    def test_custom_retrievers_require_complete_stable_configuration(self):
        course = make_course(("A", "B"))
        case = make_case("q", "q", ("A",))
        configured = evaluate_retriever_detailed(
            SyntheticRetriever(
                {"q": ("A",)},
                configuration={"implementation": "semantic-v1", "model_revision": "abc123"},
            ),
            course,
            (case,),
            cutoffs=(1,),
        )
        self.assertEqual(configured.retriever_configuration["algorithm"], "custom")
        self.assertTrue(
            str(configured.retriever_configuration["retriever_type"]).endswith(
                ".SyntheticRetriever"
            )
        )
        self.assertEqual(
            configured.retriever_configuration["parameters"],
            {"implementation": "semantic-v1", "model_revision": "abc123"},
        )

        changed_configuration = evaluate_retriever_detailed(
            SyntheticRetriever(
                {"q": ("A",)},
                configuration={"implementation": "semantic-v1", "model_revision": "def456"},
            ),
            course,
            (case,),
            cutoffs=(1,),
        )
        with self.assertRaisesRegex(ValueError, "incompatible retriever configurations"):
            compare_retrieval_evaluations(configured, changed_configuration)

        class UnconfiguredRetriever(SyntheticRetriever):
            evaluation_configuration = None

        with self.assertRaisesRegex(ValueError, "must implement evaluation_configuration"):
            evaluate_retriever_detailed(UnconfiguredRetriever({"q": ("A",)}), course, (case,))

        class InvalidConfigurationRetriever(SyntheticRetriever):
            def evaluation_configuration(self):
                return ["not", "a", "mapping"]

        with self.assertRaisesRegex(TypeError, "must return a mapping"):
            evaluate_retriever_detailed(
                InvalidConfigurationRetriever({"q": ("A",)}), course, (case,)
            )

    def test_rejects_course_and_evaluation_configuration_drift(self):
        course = make_course(("A", "B"))
        case = make_case("q", "q", ("A",))
        baseline = evaluate_retriever_detailed(
            SyntheticRetriever({"q": ("A",)}), course, (case,), cutoffs=(1,)
        )
        other_course = make_course(("A", "B"), release_id="other-release")
        different_release = evaluate_retriever_detailed(
            SyntheticRetriever({"q": ("A",)}),
            other_course,
            (case,),
            cutoffs=(1,),
        )
        with self.assertRaisesRegex(ValueError, "same course release"):
            compare_retrieval_evaluations(baseline, different_release)
        same_id_different_hash = CourseRelease(
            course.id,
            course.course_key,
            course.language,
            course.version,
            "Changed title",
            course.blocks,
            course.source,
        )
        changed_hash = evaluate_retriever_detailed(
            SyntheticRetriever({"q": ("A",)}), same_id_different_hash, (case,), cutoffs=(1,)
        )
        with self.assertRaisesRegex(ValueError, "same course release"):
            compare_retrieval_evaluations(baseline, changed_hash)
        different_retriever_config = evaluate_retriever_detailed(
            BM25Retriever(k1=2.0), course, (case,), cutoffs=(1,)
        )
        baseline_bm25 = evaluate_retriever_detailed(BM25Retriever(), course, (case,), cutoffs=(1,))
        with self.assertRaisesRegex(ValueError, "incompatible retriever configurations"):
            compare_retrieval_evaluations(baseline_bm25, different_retriever_config)
        different_cutoffs = evaluate_retriever_detailed(
            SyntheticRetriever({"q": ("A",)}), course, (case,), cutoffs=(1, 2)
        )
        with self.assertRaisesRegex(ValueError, "identical cutoffs"):
            compare_retrieval_evaluations(baseline, different_cutoffs)
        different_depth = evaluate_retriever_detailed(
            SyntheticRetriever({"q": ("A",)}),
            course,
            (case,),
            cutoffs=(1,),
            max_depth=2,
        )
        with self.assertRaisesRegex(ValueError, "identical cutoffs"):
            compare_retrieval_evaluations(baseline, different_depth)

    def test_first_relevant_rank_can_be_missing(self):
        course = make_course(("A", "B"))
        case = make_case("q", "q", ("A",))
        control = evaluate_retriever_detailed(
            SyntheticRetriever({"q": ("B",)}), course, (case,), cutoffs=(1,)
        )
        treatment = evaluate_retriever_detailed(
            SyntheticRetriever({"q": ("A",)}), course, (case,), cutoffs=(1,)
        )
        paired = compare_retrieval_evaluations(control, treatment).per_query[0]
        self.assertIsNone(paired.first_relevant_rank_control)
        self.assertEqual(paired.first_relevant_rank_treatment, 1)
        self.assertEqual(paired.rank_movements[0].control_rank, None)
        self.assertEqual(paired.rank_movements[0].treatment_rank, 1)

    def test_bm25_subclasses_are_custom_and_not_silently_replaced(self):
        class InstrumentedBM25(BM25Retriever):
            def __init__(self):
                super().__init__()
                self.retrieve_calls = 0

            def evaluation_configuration(self):
                return {"implementation": "instrumented-bm25-v1"}

            def retrieve(self, course, query, *, limit=4, activity_id=None):
                self.retrieve_calls += 1
                return super().retrieve(
                    course, query, limit=limit, activity_id=activity_id
                )

        course = make_course(("A",))
        retriever = InstrumentedBM25()
        result = evaluate_retriever_detailed(
            retriever, course, (make_case("q", "A", ("A",)),), cutoffs=(1,)
        )

        self.assertEqual(retriever.retrieve_calls, 1)
        self.assertIsNone(result.per_query[0].query_plan)
        self.assertEqual(result.retriever_configuration["algorithm"], "custom")
        self.assertTrue(
            str(result.retriever_configuration["retriever_type"]).endswith(
                ".InstrumentedBM25"
            )
        )
        self.assertEqual(
            result.retriever_configuration["parameters"],
            {"implementation": "instrumented-bm25-v1"},
        )

        language_case = make_case("q-en", "A", ("A",), query_language="en")
        with self.assertRaisesRegex(ValueError, "requires BM25Retriever exactly"):
            evaluate_retriever_detailed(retriever, course, (language_case,), cutoffs=(1,))
        self.assertEqual(retriever.retrieve_calls, 1)

    def test_bm25_default_query_language_is_preserved(self):
        course = make_course(("A",))
        result = evaluate_retriever_detailed(
            BM25Retriever(), course, (make_case("q", "A", ("A",)),), cutoffs=(1,)
        )
        self.assertIsNone(result.per_query[0].query_language)
        self.assertIsNone(result.per_query[0].query_plan["source_language"])


if __name__ == "__main__":
    unittest.main()
