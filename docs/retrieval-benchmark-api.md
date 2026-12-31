# Native retrieval benchmark API

The native benchmark API adds stable per-query evidence and paired comparisons
without changing the existing eii.retrieval.evaluate_retriever contract.

## Benchmark cases

Wrap an existing RetrievalFixture in RetrievalBenchmarkCase and supply a
stable query_id. Optional metadata records the query language, target language,
predefined evaluation stratum, and cluster identifier. A supplied target language
must match the course release language, because BM25 derives its target language
from that release. The query ID is the join key; reports are never paired by array
position or query text.

## Detailed evaluation

Use evaluate_retriever_detailed(retriever, course, cases, cutoffs=(1, 3, 5)).
The evaluator retrieves once per query to max_depth, which defaults to the
largest requested cutoff, and derives all cutoff metrics from that ranking.
max_depth is bounded by the retriever's supported maximum of 100.

Each query record retains its query-text hash, language and stratum metadata,
frozen relevant block IDs, ranked block IDs, block hashes, scores, metric
values, and (for BM25) the query plan. It rejects duplicate/unknown ranking IDs
and block hashes that do not match the evaluated release. Ranking scores must
be finite numbers or null; non-finite scores are rejected so the evidence record
remains valid canonical JSON. The evaluation-level record also retains BM25
parameters, glossary identity/version, and configured language overrides.
This preserves retrieval and glossary provenance without copying query text into
the evaluation result.

### Custom retriever configuration

Detailed evaluation of a non-BM25 retriever requires an
`evaluation_configuration()` method returning a JSON-compatible mapping.
The mapping must include every stable setting that can affect retrieval output,
such as algorithm/version, model and revision, tokenizer, index or corpus
revision, filters, reranking settings, and score/calibration parameters. The
evaluator stores this mapping with the retriever's fully qualified Python type
and freezes it into the evaluation record. Missing methods and non-mapping
results are rejected rather than silently recording only a class name.

Configuration values must be deterministic and must not contain credentials,
API keys, or other secrets. Per-query rankings are evidence outputs, not
configuration parameters; they should not be included in this mapping.

Relevance is currently binary and comes from RetrievalFixture.expected_block_ids.
Recall, precision, hit rate, and nDCG are reported at each requested cutoff.
MRR is measured through the configured max_depth; it is therefore an
MRR@max_depth result. Aggregate values are macro-averages over benchmark queries.

For mixed-language cases, query_language is applied through isolated
instances of the exact built-in BM25Retriever class. A shared retriever is not
mutated between cases.

BM25Retriever subclasses are treated as custom retrievers, not as the built-in
implementation. They must implement evaluation_configuration() so subclass-
specific behaviour is represented in provenance. Per-query query_language
overrides are currently supported only by the exact built-in BM25Retriever;
subclasses and other retriever implementations must omit these overrides until
they provide an equivalent language-aware interface. This prevents a subclass
from being silently replaced by a base BM25Retriever during evaluation.

## Paired comparisons

Use compare_retrieval_evaluations(control, treatment) to pair records by
query_id. The comparison fails closed unless both runs use the same course
release ID and hash, retriever parameters (except glossary identity in an
intentional ablation), cutoffs, maximum depth, query-ID set, query text hashes,
relevance judgments, and query metadata. Glossary ID, version, and content hash
remain recorded in each arm.

The paired report preserves, for each query and cutoff:

- Relevant block IDs lost from and gained within the top-k.
- First relevant rank before and after.
- Rank movement for each judged-relevant block.
- Recall, precision, hit-rate, MRR, and nDCG deltas.
- Whether a glossary expansion trace fired in either run.

Deltas are treatment minus control. No single global better/worse label is
assigned to a query because different metrics can move in opposite directions.

## Glossary ablation

run_glossary_ablation(course, cases, glossary, ...) creates two BM25 arms with
identical k1, b, cache size, expansion weight, course release, query set,
judgments, cutoffs, and retrieval depth. The only intended difference is that
the treatment arm has the supplied glossary enabled.

## Scope of this implementation

This API and its synthetic tests cover stable query identity, detailed metrics,
paired comparison, multiple cutoffs, per-query language configuration, and
glossary-ablation reporting. They do not establish the validity of relevance
labels or retrieval quality on real courses. Graded relevance, confidence
intervals, benchmark-manifest freezing, independent label adjudication,
language-stratified aggregate reports, and real-course evaluation remain
separate work; none is implied by passing these synthetic tests.

The original evaluate_retriever API remains available and unchanged.
