# VAL-008 Phase 3: Statistical inference specification

Status: proposed technical specification. This document does not claim that statistical inference has been implemented.

## 1. Purpose and scope

Add uncertainty estimates to the native retrieval benchmark without changing the existing binary-relevance evaluation contract. The first implementation supports paired confidence intervals for Recall@k, Precision@k and hit rate@k at every declared cutoff; MRR at the declared maximum retrieval depth; binary nDCG@k at every declared cutoff; and treatment-minus-control differences for matched glossary-expansion experiments.

The implementation must consume the immutable per-query outputs from the existing detailed evaluation and paired comparison APIs. It must not rerun retrieval during bootstrap resampling.

Out of scope:
- graded relevance or graded nDCG;
- p-values or automatic declarations of statistical significance;
- confidence intervals over human-label uncertainty;
- causal claims about educational outcomes;
- population-level generalisation across courses unless a sufficient course sample and an explicit multi-level design are added;
- automatic benchmark freezing, assessor recruitment or label adjudication.

## 2. Estimand and experimental unit

### 2.1 Primary estimand

For each metric, estimate the macro-average over the frozen benchmark query population. For a paired experiment, the primary comparison is the mean per-query treatment-minus-control difference:

**delta = mean_i(metric_treatment_i - metric_control_i)**

Both arms must contain exactly the same query IDs and fixed judgments. Pairing is by query ID, never by array position or query text. Existing strict paired-comparison validation remains mandatory.

The primary statistical endpoint must be selected and recorded before final labels are unblinded or the benchmark is frozen. Recommended working default for rank-sensitive educational retrieval is binary nDCG@5. Recall@5 and MRR@10 are key secondary metrics. This is a proposal for the protocol owner to approve before freeze, not a claim that these cutoffs are already validated. If the benchmark's operational purpose is candidate coverage rather than early ranking quality, the protocol owner may select Recall@5 instead, but must do so before observing final results.

Recommended initial metric configuration:
- cutoffs: 1, 3 and 5;
- maximum depth: 10, making the reciprocal-rank endpoint MRR@10;
- primary endpoint: nDCG@5;
- secondary endpoints: Recall@1, Recall@3, Recall@5, MRR@10, Precision@k, hit rate@k and binary nDCG@1/@3.

A final manifest must freeze these values. Do not select the primary endpoint or cutoffs after inspecting outcomes.

### 2.2 Resampling unit

The resampling unit must represent an independently sampled information need, not a document, ranking position or repeated measurement.

- If every query is independently authored and there is no meaningful shared source, each query is its own sampling unit.
- If queries share an underlying learning objective, lesson, authoring template, source prompt, or query family, assign a stable cluster_id and resample the entire cluster as one unit.
- Never split a cluster across bootstrap draws.
- If a cluster identifier is absent, use query_id as the singleton cluster key.
- A cluster must belong to one declared stratum. Reject a cluster that spans strata unless a future, explicitly specified multi-membership design is implemented.
- IDs must be namespaced by course when results from multiple courses are combined.

The query is the observation; the cluster is the resampling unit when dependence is present. Repeatedly sampled clusters must contribute repeated copies of all their queries. Do not deduplicate bootstrap samples.

### 2.3 Course-level generalisation

The initial VAL-008 release must report each course separately. Do not pool courses into one confirmatory interval unless the course-level estimand and weights have been specified before evaluation. A descriptive pooled result may be included only with its weighting rule stated (query-weighted across the selected courses or equal-course weighted); it must not be presented as evidence of generalisation to all educational courses.

If future work samples courses from a defined target population, course must become the outer resampling unit, with query clusters nested within course. Two courses are not sufficient to estimate stable between-course population variance. The number and selection of courses must be justified before making population-level claims.

## 3. Bootstrap design

### 3.1 Primary procedure

Use a paired, stratified cluster bootstrap:

1. Validate that the control and treatment evaluations are strictly paired and have identical query identity, text hashes, judgments, release identity, cutoffs, depth and metadata.
2. Construct sampling strata from the predeclared case stratum. If no stratum is declared, use one explicit all-queries stratum.
3. Within each stratum, identify the distinct resampling clusters. Preserve the number of clusters originally observed in that stratum.
4. For each replicate, sample that number of clusters with replacement within each stratum.
5. Include every query belonging to each selected cluster. A cluster selected twice contributes twice. Preserve the original query-weighted estimand within each stratum.
6. Calculate control and treatment macro metrics using the exact same sampled query multiplicities.
7. Calculate the replicate paired difference as treatment minus control.
8. Combine strata using fixed, predeclared stratum weights equal to their share of the original query population. Do not let random bootstrap composition change the target stratum weights.
9. Repeat for the configured number of replicates and calculate percentile intervals.

This preserves pairing, within-cluster dependence and the original stratum composition. It also prevents a large number of correlated paraphrases from being mistaken for the same number of independent observations.

If a stratum has only one cluster, its within-stratum sampling variance cannot be estimated by the proposed cluster bootstrap. The implementation must fail closed or explicitly mark that stratum's inferential interval unavailable; it must not silently fall back to query-level resampling. A warning should be emitted for small numbers of clusters. Twenty clusters per stratum is a planning heuristic for caution, not a universal mathematical sufficiency threshold. Adequacy must be assessed using the pilot, cluster sizes and interval stability.

### 3.2 Replications and interval

Initial confirmatory default:
- 10,000 bootstrap replicates;
- 95% two-sided percentile interval;
- explicit integer seed required;
- quantile convention fixed to Hyndman-Fan type 7 (linear interpolation);
- report bootstrap method, replication count, seed, RNG algorithm/version, confidence level, quantile convention and Python/runtime version.

The 10,000-replicate value is a reproducibility default, not evidence that the benchmark sample itself is large enough. Increasing the number of resamples reduces Monte Carlo error; it does not compensate for too few independent queries or clusters.

The NIST evaluation study by Soboroff found good empirical coverage for standard and bootstrap confidence intervals on common IR measures outside very poor retrieval-performance cases, and recommended standard intervals where statistical software is available and bootstrap percentile intervals as an equivalent practical choice when it is not. The percentile method is therefore an appropriate transparent baseline for this standard-library-first project. A BCa or studentized interval may be investigated as a sensitivity analysis, but must not silently replace the preregistered primary method.

### 3.3 Paired versus unpaired resampling

The same sampled query/cluster multiplicities must be applied to both arms. Never independently bootstrap control and treatment and subtract the two independent means for the primary paired comparison. That discards the within-query covariance and can materially widen or distort the uncertainty estimate.

Bootstrap the per-query metric values already calculated from the stored rankings. Do not bootstrap block IDs, ranks or individual documents as independent observations.

### 3.4 Stratification and weighting

Strata must be declared before final evaluation, for example language, subject area or query type. Do not create strata after looking at results.

For each replicate:
- sample clusters within each stratum;
- preserve the number of original clusters sampled in that stratum;
- calculate a query-weighted mean within each stratum, retaining all queries of each sampled cluster;
- combine stratum estimates using fixed original query-share weights.

Reports must include the query and cluster counts, cluster-size distribution and fixed stratum weights. If cluster sizes are highly unequal, provide a sensitivity analysis using equal-cluster weighting and explain that it answers a different estimand.

### 3.5 Random-number reproducibility

Use Python's standard-library random.Random with an explicitly versioned helper that derives unbiased integer indices only from the documented 53-bit random() stream. Do not call randrange, sample or choice, whose internal selection algorithms are not part of this protocol. The helper should convert random() to an integer in [0, 2^53), reject values above the largest multiple of the requested range, and then take the remainder. Name this algorithm python-mt19937-random53-randbelow-v1. Sort strata and cluster identifiers canonically before drawing so input row order cannot change the stream.

Require a non-negative integer seed. Record the RNG algorithm identifier, seed, Python implementation and version. Golden-vector tests must prove the same draws on CPython 3.11 through 3.14. A different RNG or sampling algorithm requires a new algorithm identifier and manifest compatibility version.

Avoid a new mandatory runtime dependency solely for bootstrap sampling. If an optional numerical library is proposed, justify its bit-stream stability, pin it in the evaluation environment, and preserve a standard-library-compatible report reader.

## 4. Outputs and interpretation

For each metric and cutoff, report:
- control point estimate;
- treatment point estimate;
- paired treatment-minus-control point estimate;
- lower and upper confidence limits;
- number of observations and independent clusters;
- effective stratum weights;
- bootstrap configuration and warnings.

MRR is reported at the declared max_depth, not at an implied cutoff. Every metric key must include its cutoff/depth where applicable.

The report must clearly distinguish the interval for the control arm, the interval for the treatment arm, and the interval for the paired difference.

The primary interpretation is based on the paired-difference interval. If it includes zero, the data do not establish a direction of effect at the stated interval level. If it excludes zero, report the estimate and interval; do not translate this alone into practical importance or educational benefit.

Only the predeclared primary endpoint supports a confirmatory claim. Secondary endpoints are descriptive unless a multiplicity procedure is specified. If formal confirmatory claims are made for multiple secondary metrics, control family-wise error (for example with Holm adjustment) or pre-register another defensible multiplicity strategy. Do not infer significance from overlap or non-overlap of separate arm confidence intervals.

No automatic better/worse label should be emitted when metrics disagree. Report metric-specific outcomes and trade-offs.

## 5. Missing judgments and assessment coverage

An unjudged document is not a non-relevant document. The primary binary Recall@k and nDCG@k reports require complete judgments for every document appearing in every evaluated top-k ranking. Before final evaluation:
- pool candidate documents from a predeclared set of systems and configurations;
- judge the union required by the declared evaluation depth;
- include a documented audit sample of documents outside the pool to investigate pool incompleteness;
- fail closed when any evaluated top-k contains an unjudged document.

There is a second, distinct completeness issue: the denominator of Recall@k is the set of all relevant documents for the query. If qrels are based on a pool rather than exhaustive judgments of the entire course collection, the number of known relevant documents may be incomplete even when every evaluated top-k result is judged. In that case, report the metric explicitly as qrels-relative Recall@k (or judged-pool-relative Recall@k); do not describe it as corpus-wide recall. Corpus-wide Recall@k is defensible only when the relevant-document set is exhaustively judged for that query or a separately validated estimation method is used. A random out-of-pool audit can reveal incompleteness but does not prove that the pool is complete.

For larger collections where exhaustive judgments are infeasible, any incomplete-judgment metric such as bpref or inferred AP must be a separately specified sensitivity analysis, not silently substituted for the primary metrics. The report must state pool construction, judgment coverage, and whether recall is qrels-relative or corpus-wide.

Pooling can bias evaluation toward systems that contributed documents to the pool. See the NIST/SIGIR work on incomplete and biased judgments in the references.

### Explicit qrels representation and backward compatibility

The current RetrievalFixture stores expected_block_ids but does not distinguish a judged-negative block from an unjudged block. That is insufficient for pooled real-course qrels. Phase 3 must add an explicit immutable judgment record, for example:

- query_id and course_release_id;
- judged_block_ids: all blocks that received an explicit human relevance decision;
- relevant_block_ids: the judged subset assigned relevance 1;
- qrels_version and qrels_hash;
- completeness: exhaustive_for_course or pooled;
- optional provenance reference to the assessor/adjudication record, without exposing assessor identity in public output.

Enforce relevant_block_ids as a subset of judged_block_ids. A block absent from judged_block_ids is unknown, not relevance 0. A block in judged_block_ids but absent from relevant_block_ids is an explicit judged-negative.

For backward compatibility, the existing expected_block_ids path may retain its current complete-judgment semantics for legacy fixtures and callers. However, a frozen VAL-008 v1.0 manifest must require explicit qrels status; official benchmark mode must reject cases that provide only expected_block_ids. Do not reinterpret legacy callers silently.

The detailed query evidence must preserve judged_block_ids and qrels completeness. Evaluation must reject any unjudged block appearing in a requested top-k. Strict paired comparison must require identical qrels version/hash and judged/relevant sets in both arms.

When completeness is pooled rather than exhaustive, Recall@k and nDCG@k must be explicitly named qrels-relative/judged-pool-relative. They are not corpus-wide metrics. Only exhaustive judgments of the course collection for that query permit an unqualified corpus-wide recall claim.


## 6. API and data-model proposal

Add a dedicated module, preferably src/eii/retrieval_benchmark_statistics.py, without bloating the existing evaluator.

Proposed immutable types:
- BootstrapConfiguration: replicates, confidence level, seed, method, quantile method, resampling unit and RNG identity;
- MetricConfidenceInterval: metric name, cutoff/depth, control estimate, treatment estimate, paired difference, lower and upper limits, observation and cluster counts;
- RetrievalBootstrapInference: paired comparison identity, metric intervals, configuration, stratum summary and warnings.

Proposed supporting provenance type:
- EvaluationProvenance: manifest ID/hash, qrels version/hash, code revision and evaluation protocol version. These values are not all present in the current RetrievalComparison model and must be supplied explicitly or read from a validated frozen manifest. Never fabricate or infer a qrels hash from the per-query labels.

Proposed API:
bootstrap_retrieval_comparison(comparison, *, configuration, provenance) -> RetrievalBootstrapInference

The function must:
- revalidate query identity, judgments, metric keys, course release, cutoffs, depth, strata and cluster assignments; a Python type instance alone is not proof that the comparison was constructed by the strict comparison function;
- validate that per-query metric keys are complete and finite;
- operate only on immutable per-query metric values;
- reject invalid seeds, confidence levels, replicate counts and resampling plans;
- fail on cluster/stratum inconsistencies and non-estimable cluster strata;
- require explicit EvaluationProvenance for any frozen or publishable report;
- return serializable immutable result types;
- not change evaluate_retriever_detailed, compare_retrieval_evaluations or run_glossary_ablation behaviour.

Prefer pure functions and standard-library types. Do not add a second interpretation of the course or query records.

## 7. Validation and reporting

Unit, property and adversarial tests must establish:
- exact pairing and zero-width intervals for identical arms;
- known enumerable distributions on micro-fixtures;
- deterministic results for identical seeds/configurations;
- sensitivity to seed without allowing data/order mutation;
- cluster integrity and fixed stratum weights;
- rejection of invalid and unestimable input;
- consistency between point estimates and existing aggregate metrics;
- no mutation of source evaluations;
- correct interval bounds and finite ordered output;
- supported Python 3.11 through 3.14 behaviour.

A statistical simulation study should assess empirical coverage and bias under independent query sampling, positive within-cluster correlation, unequal cluster sizes, imbalanced strata, small numbers of clusters, highly skewed and near-zero retrieval performance, and identical/strongly correlated treatment/control outcomes.

Use known data-generating processes and repeated outer simulations. Report empirical 95% coverage and interval width. This validates the implementation under tested assumptions; it does not prove that real benchmark samples satisfy those assumptions.

## 8. Limitations to state in every report

Bootstrap intervals quantify sampling uncertainty under the specified resampling design. They do not account for:
- incorrect or incomplete relevance labels;
- assessor disagreement unless a separate label-uncertainty model is added;
- course selection bias;
- language or subject domains absent from the sample;
- leakage from benchmark tuning;
- distribution shift;
- educational impact on learner outcomes.

Do not conflate confidence intervals with label reliability or external validity.

## 9. References

1. Ian M. Soboroff (2014), [Computing confidence intervals for common IR measures](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=917303), NIST / EVIA 2014. Empirical comparison of standard and bootstrap confidence intervals for common retrieval measures.
2. Ellen M. Voorhees, Daniel V. Samarov and Ian M. Soboroff (2017), [Using Replicates in Information Retrieval Evaluation](https://doi.org/10.1145/3086701), ACM Transactions on Information Systems 36(2). Studies topic-system interactions and bootstrap ANOVA using repeated document partitions.
3. Stefan Büttcher, Charles L. A. Clarke, Peter C. Yeung and Ian Soboroff (2007), [Reliable Information Retrieval Evaluation With Incomplete and Biased Judgements](https://www.nist.gov/publications/reliable-information-retrieval-evaluation-incomplete-and-biased-judgements), SIGIR. Explains bias from incomplete pools and evaluates mitigation.
4. C. E. Buckley, Darrin L. Dimmick, Ian Soboroff and Ellen M. Voorhees (2007), [Bias and the Limits of Pooling for Large Collections](https://www.nist.gov/publications/bias-and-limits-pooling-large-collections), NIST. Discusses how pool composition and collection size affect judgment bias.
5. Ellen M. Voorhees and Donna K. Harman (eds.), [TREC: Experiment and Evaluation in Information Retrieval](https://trec.nist.gov/), NIST. Background on test collections, topics, pools and relevance assessment.
