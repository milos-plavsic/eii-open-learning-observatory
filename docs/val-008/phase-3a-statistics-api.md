# VAL-008 Phase 3A: initial paired-bootstrap API

Status: implementation draft. This increment supplies exploratory paired intervals only; it does not complete VAL-008 or implement the preregistered confidence-coverage study.

## API

Use `bootstrap_retrieval_comparison(comparison, config)` with the immutable `RetrievalComparison` produced by the native detailed-evaluation API. The function never reruns retrieval.

The result contains arm intervals and paired treatment-minus-control intervals for Recall@k, Precision@k, hit rate@k, MRR@max_depth and binary nDCG@k. It retains the explicit seed, RNG algorithm, quantile convention, input hash, original stratum weights, signature-group query shares, cluster counts and adequacy warnings.

## Resampling

The initial implementation uses paired cluster resampling. Missing cluster IDs become query-level singleton units. Declared dependency clusters remain intact, including families spanning language/query strata. Clusters are grouped by their canonical sorted membership signature and sampled with replacement within each signature group. A sampled cluster's multiplicity is shared across all its queries/strata and both arms.

The fixed point estimator is query-weighted within strata and uses the observed original group shares. Signature groups with fewer than two clusters are rejected as non-estimable.

## Reproducibility

Intervals use the Hyndman-Fan type-7 sample quantile. The random draw helper uses Python's MT19937-backed `random()` output on the 53-bit grid. For range `n`, it computes `limit=(2^53 // n)*n`, draws `u=floor(random()*2^53)`, accepts only `u < limit`, and returns `u % n`. Equality is rejected.

## Scientific and release boundary

`confirmatory_eligible` is always false in this increment. The legacy comparison API does not carry explicit judged-negative versus unjudged qrels, qrels identity/coverage, a frozen eligible-frame/SRSWOR selection manifest, planned-versus-realized signature evidence, or the completed S01-S24 coverage simulation. External human-label validity, adjudication, and rights/privacy approvals remain separate gates.

Passing unit tests or CI establishes software behaviour only. It does not establish relevance-label validity, real-course retrieval performance, educational impact, Petlja compatibility, independent security assurance, or production certification.

## Follow-up work

Add explicit qrels and official benchmark-manifest inputs, selection-probability provenance and signature validation, the preregistered simulation generator/coverage workflow, machine-readable benchmark report schemas, and independent statistical/code review before any confirmatory use.
