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

Separate the finite benchmark description from the inferential target.

**Finite benchmark estimand.** The macro-average over the frozen query set is an exact descriptive quantity. Once rankings and qrels are fixed, this finite-set score and the paired treatment-minus-control difference are observed exactly; a bootstrap interval is not uncertainty about those finite sets.

**Conditional superpopulation estimand.** A bootstrap interval may be reported only when the protocol defines a hypothetical population of possible information-need clusters generated under the same query-elicitation process, within the same selected course release(s) and declared strata. The estimand is the expected query-weighted metric (or paired treatment-minus-control difference) over repeat draws of such clusters, conditional on the selected course release(s), retrieval configurations and relevance rubric.

**Weighting decision: query-weighted is the primary v1.0 estimand, not equal-information-need weighting.** Each eligible query variant is one observation and receives equal weight within its declared stratum. A cluster's contribution is therefore proportional to the number of its predeclared query variants represented in that stratum. This answers: "How well does the system serve a randomly selected query formulation from the frozen query-elicitation process?" It does not answer: "How well does the system serve a randomly selected underlying information need?" These are different estimands and must not be conflated.

To prevent accidental query multiplication from changing the target, the query-elicitation protocol must define, before outcomes are inspected, the permitted variant types and a fixed generation/allocation rule per information need and stratum. Record every eligible and retained variant, including excluded variants and reasons. Do not add paraphrases, translations or query variants selectively after seeing system results. The manifest must report the distribution of query counts per cluster and per cluster-stratum cell. A sensitivity analysis that gives each information-need cluster equal total weight may be reported separately when the design supports it, but it must not replace the preregistered query-weighted primary result or be described as the same estimand. It does not generalise to unselected courses, all education, all learners, or languages/subjects absent from the sampling frame.

The preferred design is to define an eligible information-need-cluster frame within each selected course before system evaluation, plan the language/query-type strata represented by each information need, assign each eligible cluster its canonical stratum-membership signature, and select clusters using a documented probability sample within each membership-signature group. Author query variants only after the underlying information need has been selected, preserving the planned signature. Cluster IDs represent independently selected information needs; translations, paraphrases and repeated formulations are observations nested within the same cluster. Record frame size and inclusion probabilities by signature group, selection method, non-response/replacement and any sampling weights. If query clusters are instead chosen purposively or by convenience without a defensible frame, the bootstrap is model-based and conditional on an exchangeability assumption for the observed clusters. Label the interval as a model-based stability interval; do not imply design-based coverage or population representativeness. If exchangeability is not defensible, report finite-benchmark point estimates without an inferential interval.

The percentile cluster bootstrap specified here is a superpopulation procedure; a probability-sampled finite frame does not by itself turn it into a design-based confidence interval for that finite frame. If the intended target is the enumerated finite frame itself, either evaluate every eligible cluster (making the frame mean exact) or specify a design-based variance estimator that matches the actual without-replacement/multistage design, including finite-population corrections and inclusion probabilities where required. Such a survey-design estimator is outside this initial Phase 3 percentile-bootstrap implementation and must not be approximated by relabeling the present interval.

For a paired experiment, the paired comparison estimand is the mean per-query treatment-minus-control difference within the stated target. Both arms must contain exactly the same query IDs and fixed judgments. Pairing is by query ID, never by array position or query text. Existing strict paired-comparison validation remains mandatory.

**Stratum weights.** By default, fixed weights are the frozen benchmark's observed query shares within the selected course(s); this makes the target a repeat sample with the same stratum mix. External target-population shares may replace these only when they come from a documented independent frame or external source, are justified for the stated target population, and are preregistered before evaluation. Never choose weights after inspecting retrieval results. Report both observed shares and the weights actually used.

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
- A cluster may contain queries from multiple strata (for example, Serbian and English translations of the same information need). Never split such a cluster or assign a new independent cluster ID merely to make its queries fit separate strata.
- Define each cluster's **stratum-membership signature** as the sorted set of distinct query strata represented in that cluster. Clusters with the same signature form a resampling group. A query stratum is a declared joint cell such as language × query type; its definition is fixed before evaluation.
- IDs must be namespaced by course when results from multiple courses are combined.

The query is the observation; the entire information-need cluster is the resampling unit when dependence is present. One cluster-level draw/multiplicity applies to all its queries, all represented strata and both experimental arms. Repeatedly sampled clusters must contribute repeated copies of all their queries. Do not deduplicate bootstrap samples.

### 2.3 Course-level generalisation

The initial VAL-008 release must report each course separately. Do not pool courses into one confirmatory interval unless the course-level estimand and weights have been specified before evaluation. A descriptive pooled result may be included only with its weighting rule stated (query-weighted across the selected courses or equal-course weighted); it must not be presented as evidence of generalisation to all educational courses.

If future work samples courses from a defined target population, course must become the outer resampling unit, with query clusters nested within course. Two courses are not sufficient to estimate stable between-course population variance. The number and selection of courses must be justified before making population-level claims.

## 3. Bootstrap design

### 3.1 Primary procedure

Use a paired, stratified cluster bootstrap:

1. Validate that the control and treatment evaluations are strictly paired and have identical query identity, text hashes, judgments, release identity, cutoffs, depth and metadata.
2. Construct the predeclared joint query strata and compute each cluster's sorted stratum-membership signature.
3. Group whole clusters by identical membership signature. Each cluster belongs to exactly one such group, even when it contains queries from several strata.
4. Within each membership-signature group, sample with replacement the same number of whole clusters as originally observed in that group. Do not sample query rows separately within a cluster.
5. Apply each selected cluster's multiplicity to every query in that cluster, across all represented strata and both treatment arms.
6. Within each replicate, compute a query-weighted mean separately for each query stratum. Combine those stratum estimates using the fixed weights declared in the estimand section.
7. Calculate treatment-minus-control from the same sampled cluster multiplicities and fixed stratum weights.
8. Repeat for the configured number of replicates and calculate percentile intervals.

This is a project-specific stratified cluster bootstrap over cluster-membership signatures. It preserves cross-stratum dependence: translated or paraphrased query families move together, while stratum-specific estimates remain defined and fixed stratum weights are applied in every replicate. It does not split a cluster to satisfy a language or query-type stratum. The signature-group design is not treated as a generic off-the-shelf survey bootstrap; its empirical coverage must be tested under crossed language/query-type clusters, heterogeneous cluster sizes and imbalanced signature groups before it is used for confirmatory inference. Standard stratified cluster bootstrap practice likewise samples whole clusters within declared strata; this extension uses membership signatures as the cluster-level sampling strata when a cluster spans multiple query strata.

A membership-signature group containing fewer than two independently sampled clusters is non-estimable for a confirmatory cluster-bootstrap interval. Fail closed for the confirmatory interval or explicitly return it as unavailable with the affected signature and stratum counts. Do not split its clusters, silently fall back to query-level resampling, or pretend that repeated copies of a single cluster provide independent information. Report the number of independent clusters per signature and a warning for small group counts. Twenty clusters per signature is a planning heuristic for caution, not a universal mathematical sufficiency threshold. Adequacy must be assessed from the sampling frame, cluster sizes and simulation/pilot work.

**Operational small-group policy for the initial implementation.** Report independent cluster count for every membership signature, not merely query count. Apply these conservative default tiers to confirmatory use:
- **1 cluster:** non-estimable; no interval.
- **2–9 clusters:** exploratory/stability interval only; suppress confirmatory interpretation.
- **10–19 clusters:** high-uncertainty warning; confirmatory use is permitted only if the exact signature-size and dependence regime is covered by the preregistered simulation validation and meets its coverage criterion.
- **20 or more clusters:** eligible for consideration, not an automatic adequacy pass; simulation coverage, cluster-size imbalance, stratum composition and the declared estimand must still be checked.

These are operational guardrails, not universal mathematical cutoffs. The implementation must expose the tier and reason in machine-readable output and human-readable reports. It must never upgrade a group solely because the number of bootstrap replicates is large.

#### Preregistered simulation design and decision rule

The simulation plan is a validation design, not a tuning exercise. Freeze this matrix, the generator implementation, master seed and analysis code before inspecting any final VAL-008 benchmark outcomes. The final benchmark corpus and its observed treatment effects must not be used to choose data-generating parameters, thresholds or bootstrap variants.

**Core scenario matrix.** Evaluate each feasible combination below. If a combination is structurally impossible (for example, a requested signature group cannot contain the specified number of distinct clusters), record it as not applicable with a reason rather than silently omitting it.

| Dimension | Required levels |
|---|---|
| Independent clusters per membership-signature group | 2, 3, 5, 10, 15, 20, 30, 50 |
| Number of signature groups / crossed-stratum structure | 1; 2 with disjoint signatures; 2 with clusters spanning two query strata; 4 with crossed language × query-type memberships |
| Within-cluster dependence (observed-scale target ICC) | 0.00, 0.10, 0.30, 0.60 |
| Cluster-size pattern | equal; moderate imbalance (coefficient of variation approximately 0.5); high imbalance (coefficient of variation approximately 1.0), with the realized size distribution reported |
| Query count per cluster | 1–2; 3–5; 6–10, allocated before outcome generation and reported by signature |
| Stratum composition | balanced; imbalanced (largest-to-smallest query share approximately 4:1) |
| Control metric level | low (0.05); middle (0.50); high (0.95) |
| Paired arm dependence | identical arms; strongly correlated paired outcomes; moderate paired correlation |
| Treatment effect on the metric scale | 0.00; +0.02; +0.05, truncated only by the metric's valid [0,1] bounds |

Use a documented bounded-outcome generator with shared cluster effects and paired query-level innovations so dependence within clusters and correlation between arms are represented. Calibrate generator parameters to the **observed-scale** ICC targets above; report achieved ICC and Monte Carlo error of that calibration. Generate the control and treatment outcomes jointly, not as independent arms. State the exact generator equations, parameterization, truncation/boundary handling and calibration procedure in the simulation report before running the final study. Include stress scenarios for near-zero/high performance, unequal cluster sizes, rare signature groups, and cross-stratum clusters with unbalanced query counts. Do not claim that the matrix exhausts all possible real-world dependence structures.

**Replications and random streams.** Run at least 10,000 independent outer datasets per scenario for the final validation study. Use a fixed, recorded master seed and derive a deterministic scenario/repetition seed from the master seed plus the canonical scenario ID and repetition index (for example, SHA-256 over a versioned, unambiguous serialization). Separate the outer data-generation stream from the inner bootstrap stream. Record generator version, bootstrap algorithm ID, scenario ID, seed derivation version, all configuration values, software/runtime versions, code commit and output hashes. Publish the per-scenario coverage numerator/denominator, mean width, bias, achieved ICC and Monte Carlo standard error. A changed generator or scenario definition creates a new simulation-plan version and requires a rerun; do not compare selectively chosen scenarios.

**Coverage acceptance rule.** For each scenario used to support confirmatory inference, calculate a two-sided 95% Wilson score interval for the empirical coverage proportion. A scenario passes only if (a) its observed coverage is between 0.93 and 0.97 inclusive and (b) the entire Wilson interval lies inside [0.93, 0.97]. If either condition fails, or the Wilson interval overlaps either tolerance boundary, increase that scenario to 50,000 outer datasets using the preregistered continuation of its seed sequence. Recalculate the interval once at that fixed maximum. If it still does not meet both conditions, classify that scenario as **not validated** and retain the relevant cluster-size/dependence regime restriction. Do not average passing and failing scenarios into a single coverage score, and do not use a favorable aggregate to override a failed regime. Report MCSE; at p=0.95 and 10,000 replications its approximate value is 0.218 percentage points. Report bias and mean interval width as mandatory diagnostics; neither can override a coverage failure. Any post hoc change to the matrix, generator or acceptance rule must be labeled exploratory and cannot establish confirmatory eligibility.

The cluster-count tiers remain operational warnings, not universal statistical laws. Confirmatory eligibility is specific to the simulated regime that passed and to the stated sampling assumptions; interpolation to an untested regime must be justified and otherwise remains restricted.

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

Strata must be declared before final evaluation, for example the joint cell language × query type. Do not create strata after looking at results. Query clusters may span these strata.

For each replicate:
- group whole clusters by their sorted stratum-membership signature;
- sample clusters with replacement within each signature group, retaining the original number of clusters in that group;
- carry every selected cluster's queries to all their represented strata with one shared multiplicity;
- calculate a query-weighted mean within each stratum;
- combine stratum estimates using the fixed weights from the declared estimand.

Fixed weights default to the observed benchmark query shares, not random replicate shares. If external target-population weights are available, record their source and preregister them before evaluation. Reports must include query and cluster counts by stratum and membership signature, cluster-size distribution, observed stratum shares, and the weights actually applied. If a membership-signature group has fewer than two independently sampled clusters, the confirmatory interval is unavailable unless the sampling design identifies those units as certainty units and the inference procedure is adjusted explicitly.

### 3.5 Random-number reproducibility

Use Python's standard-library random.Random with an explicitly versioned helper that derives unbiased integer indices only from the documented 53-bit random() stream. Let N = 2^53 and require 1 <= n <= N for a requested range size n. Compute limit = (N // n) * n. For each draw set u = floor(random() * N), so 0 <= u < N. Accept only when **u < limit**, returning u % n. Reject and draw again when **u >= limit**; in particular, u == limit must be rejected (unless limit == N, when that value is impossible). This strict inequality is required to avoid modulo bias. Do not call randrange, sample or choice, whose internal selection algorithms are not part of this protocol. Name this algorithm python-mt19937-random53-randbelow-v1. Sort membership signatures, strata and cluster identifiers canonically before drawing so input row order cannot change the stream.

Require a non-negative integer seed. Record the RNG algorithm identifier, seed, Python implementation and version. Golden-vector tests must prove the same draws on CPython 3.11 through 3.14. Boundary tests must force u = limit - 1 (accept), u = limit (reject), and u = N - 1 (reject whenever limit < N). A different RNG or sampling algorithm requires a new algorithm identifier and manifest compatibility version.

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

A statistical simulation study should assess empirical coverage and bias under independent query sampling, positive within-cluster correlation, unequal cluster sizes, imbalanced strata, small numbers of clusters, cross-stratum clusters grouped by membership signature, unbalanced signature-group sizes, near-singleton signature groups, highly skewed and near-zero retrieval performance, and identical/strongly correlated treatment/control outcomes.

Use known data-generating processes and repeated outer simulations. Report empirical 95% coverage and interval width. This validates the implementation under tested assumptions; it does not prove that real benchmark samples satisfy those assumptions.

## 8. Limitations to state in every report

The finite frozen benchmark scores are exact descriptions of the frozen set. A superpopulation bootstrap interval is conditional on the stated selected courses, query-cluster frame, exchangeability/probability-sampling assumptions and fixed weights. If queries were selected purposively without a defensible frame, label the interval as model-based stability analysis, not design-based population inference. Bootstrap intervals do not account for:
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
2. StataCorp, [bsample: Sampling with replacement](https://www.stata.com/manuals13/rbsample.pdf). Documents the standard cluster-bootstrap and stratified-cluster-bootstrap design in which whole clusters are sampled within strata. VAL-008's membership-signature grouping is a project-specific extension for clusters whose query members span multiple query strata; it requires its own simulation coverage validation.
3. Ellen M. Voorhees, Daniel V. Samarov and Ian M. Soboroff (2017), [Using Replicates in Information Retrieval Evaluation](https://doi.org/10.1145/3086701), ACM Transactions on Information Systems 36(2). Studies topic-system interactions and bootstrap ANOVA using repeated document partitions.
4. Stefan Büttcher, Charles L. A. Clarke, Peter C. Yeung and Ian Soboroff (2007), [Reliable Information Retrieval Evaluation With Incomplete and Biased Judgements](https://www.nist.gov/publications/reliable-information-retrieval-evaluation-incomplete-and-biased-judgements), SIGIR. Explains bias from incomplete pools and evaluates mitigation.
5. C. E. Buckley, Darrin L. Dimmick, Ian Soboroff and Ellen M. Voorhees (2007), [Bias and the Limits of Pooling for Large Collections](https://www.nist.gov/publications/bias-and-limits-pooling-large-collections), NIST. Discusses how pool composition and collection size affect judgment bias.
6. Ellen M. Voorhees and Donna K. Harman (eds.), [TREC: Experiment and Evaluation in Information Retrieval](https://trec.nist.gov/), NIST. Background on test collections, topics, pools and relevance assessment.
