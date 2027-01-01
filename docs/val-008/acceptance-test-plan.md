# VAL-008 statistical inference acceptance test plan

Status: specification of future acceptance tests. These tests are not yet implemented or passing. A Phase 3 implementation PR must add executable tests that satisfy every required case below.

## Test layers

1. Unit tests for pure resampling, aggregation and interval functions.
2. Property-based tests for invariants across randomized query/cluster layouts.
3. Deterministic micro-fixtures with analytically enumerable bootstrap distributions.
4. Simulation tests for empirical coverage, bias and interval width.
5. Integration tests using the existing RetrievalComparison output.
6. CI tests across supported Python 3.11, 3.12, 3.13 and 3.14.

## Required unit and contract tests

| ID | Test | Setup | Required result |
|---|---|---|---|
| CI-01 | Identical arms | Control and treatment per-query metrics are identical | Every paired delta is exactly zero; every bootstrap delta interval is [0, 0] |
| CI-02 | Pairing | Two queries have opposite treatment effects | Same sampled IDs/multiplicities are used in both arms; independent-arm resampling is never used |
| CI-03 | Enumerated micro-fixture | Two query deltas are +0.5 and -0.5; sample two queries with replacement; enumerate all four ordered draws | Bootstrap deltas are [-0.5, 0, 0, +0.5]; type-7 95% percentile limits are [-0.4625, +0.4625] |
| CI-04 | Paired covariance | Both arms are highly correlated per query | Paired interval reflects per-query differences and is not computed from separate arm intervals |
| CI-05 | Seed determinism | Identical input/configuration/seed | Identical resample stream and serialized report |
| CI-06 | Seed provenance | Same data with a different seed | Seed and RNG metadata change; point estimate remains unchanged |
| CI-07 | Row-order invariance | Shuffle input query order | Same result after canonical pairing by query_id |
| CI-08 | Cluster integrity | Multiple queries share a cluster_id | Every draw includes all queries in a selected cluster; no partial cluster appears |
| CI-09 | Cluster multiplicity | A cluster is sampled twice | Its queries appear twice in the replicate; duplicates are not deduplicated |
| CI-10 | Singleton fallback | cluster_id absent and no dependency group declared | Each query is a singleton resampling unit |
| CI-11 | Stratum preservation | Multiple strata with unequal original sizes | Original stratum weights remain fixed in each replicate |
| CI-12 | Cross-stratum cluster | A translated/paraphrased query family contains queries in multiple strata | Preserve one cluster_id and one shared draw/multiplicity across every represented stratum; do not reject or split it |
| CI-13 | Non-estimable signature group | A cluster-membership-signature group has only one independent cluster | No query-level fallback; explicit error or unavailable confirmatory interval with reason |
| CI-14 | Unequal clusters | Cluster sizes differ | Query-weighted estimand is preserved and documented |
| CI-15 | Metric coverage | All supported metric families and cutoffs supplied | Every declared metric/cutoff has a result; MRR names max_depth |
| CI-16 | Finite values | NaN, infinity or invalid metric values supplied | Input rejected; no non-finite JSON output |
| CI-17 | Configuration validation | Invalid confidence level, zero/negative replicas or missing seed | Input rejected |
| CI-18 | Minimum replication policy for a single production benchmark report | Single-report production bootstrap with B below 10,000 | Rejected for a confirmatory production report or explicitly marked exploratory; does not apply to inner replicates in the nested coverage simulation, whose single frozen B is selected under CI-50 and reported separately from the production-report default |
| CI-19 | Immutable inputs | Run inference then compare source objects | Source evaluation and comparison remain unchanged |
| CI-20 | Point estimate agreement under declared mixture weights | Bootstrap report uses frozen W_h and lambda_{g|h} weights | With default observed lambda, the reported point estimate exactly matches the existing query-weighted aggregate/delta; with external target lambda, it matches an independent recomputation using that exact preregistered target mixture, not the unweighted default aggregate |
| CI-21 | Bounds | Randomized valid input | Lower limit <= point estimate <= upper limit and all values finite |
| CI-22 | Empty / incomplete pairs | Query missing from one arm or labels differ | Reject before resampling |
| CI-23 | No unjudged top-k | Evaluated top-k includes an unjudged block | Final benchmark report fails closed |
| CI-24 | Provenance | Generate a frozen report | Requires manifest ID/hash, qrels version/hash, code revision, method, resampling unit, strata, cluster counts, seed, RNG identity, replicate count and quantile convention |
| CI-25 | Runtime compatibility | Run supported Python matrix | Golden resampling vectors and serialized report remain stable |
| CI-26 | Incomplete qrels denominator | Pool is not exhaustive for a query | Metric is labeled qrels-relative Recall@k/nDCG@k; no corpus-wide claim is emitted |
| CI-27 | RNG golden vector | Fixed seed and canonical sorted cluster/stratum inputs | The named random53 randbelow helper returns the same index stream on CPython 3.11–3.14 |
| CI-28 | Course aggregation | Courses have unequal query counts | Per-course results remain primary; any pooled descriptive aggregate applies and reports preregistered fixed weights |
| CI-29 | Judged negative vs unjudged | A query has a judged negative block and a separate unjudged block | They remain distinct; only the former counts as relevance 0 |
| CI-30 | Official qrels requirement | Final VAL-008 mode receives only legacy expected_block_ids | Reject because official mode requires explicit qrels judgment coverage |
| CI-31 | Paired qrels identity | Two arms have different qrels version/hash or judgment sets | Reject before inference even when relevant IDs happen to match |
| CI-32 | Inference target | Frozen query set is a finite census versus sampled clusters from a defined frame | Finite-set score is exact; superpopulation interval names its target, conditioning, selection assumptions and weight basis |
| CI-33 | Cross-stratum family fixture | Related query variants share a cluster across sr/en strata | Whole family is sampled together; each draw applies identical cluster multiplicity across languages and both arms |
| CI-34 | Membership-signature grouping | Multiple cluster families share a stratum-membership signature | Resample whole clusters only within their signature group; preserve group draw counts and fixed stratum weights |
| CI-35 | RNG strict boundary | Force u=limit-1, u=limit and u=N-1 for a non-dividing n | Accept limit-1; reject limit and N-1; accepted values are exactly [0, limit) |
| CI-36 | Purposive query selection | No eligible cluster frame or probability sampling record is supplied | Report only finite benchmark score or explicitly label interval model-based stability; no design-based representativeness claim |
| CI-37 | Stratum and signature-group weight provenance | Observed W_h/lambda_{g|h} shares and independently sourced external target shares are supplied | Report both observed shares and the exact W_h/lambda_{g|h} used; validate nonnegative weights summing to one in their respective margins and represented cells; reject post-outcome, undocumented or frame-cluster-count-only proxy weights |
| CI-38 | Query versus information-need weighting | A cluster has multiple predeclared variants in one stratum | Primary query-weighted estimate gives each frozen query equal weight; cluster contribution follows its query count; report cluster-size distribution |
| CI-39 | Variant generation freeze | Variant counts differ or are changed after outcome inspection | Reject unmanifested variants or flag protocol deviation; do not silently alter the estimand |
| CI-40 | Equal-cluster sensitivity | Query-weighted primary and equal-information-need sensitivity are both requested | Report as distinct estimands with separate labels and weights; never substitute one for the other |
| CI-41 | Small signature group tiers | Membership-signature groups contain 1, 2, 5, 10, 15, 20 and 30 clusters | Apply non-estimable/exploratory/restricted/eligible tiers exactly; 20+ is not an automatic adequacy pass |
| CI-42 | Simulation-backed adequacy | Coverage simulation is run for each supported group-size/dependence regime | Confirmatory use is allowed only for validated regimes meeting preregistered coverage and Monte Carlo precision criteria; otherwise restriction remains |
| CI-43 | Positive/negative agreement | Two-rater binary table has known a,b,c,d counts | Positive agreement = 2a/(2a+b+c); negative agreement = 2d/(2d+b+c); raw agreement and marginal prevalence match the table |
| CI-44 | Degenerate agreement | A class-specific denominator or kappa denominator is zero | Statistic is reported NA with explicit reason, not zero or an exception hidden from the report |
| CI-45 | Agreement independence | Multiple document judgments belong to the same query | Any agreement uncertainty procedure resamples the query-level or higher independent unit, not individual pairs |
| CI-46 | Governance gate | A course lacks any required rights/privacy/storage/retention approval | Collection/assessor assignment is blocked and source remains quarantined |
| CI-47 | Governance change control | Source, purpose, recipient, hosting jurisdiction or publication plan changes | Require renewed approval before further processing or release |

## Synthetic fixture for exact interval arithmetic

Use two independently sampled query units with per-query paired deltas. This fixture tests exact arithmetic for a small exhaustive bootstrap distribution only; it is not a permitted confirmatory replicate count:

| Query | Control metric | Treatment metric | Difference |
|---|---:|---:|---:|
| q1 | 0.25 | 0.75 | +0.50 |
| q2 | 0.75 | 0.25 | -0.50 |

For sample size two and exhaustive enumeration of the four ordered samples with replacement:

| Draw | Resampled queries | Mean paired delta |
|---|---|---:|
| 1 | q1, q1 | +0.50 |
| 2 | q1, q2 | 0.00 |
| 3 | q2, q1 | 0.00 |
| 4 | q2, q2 | -0.50 |

Sorted distribution: [-0.50, 0, 0, +0.50]. With the type-7 quantile convention, the 2.5th and 97.5th percentiles are -0.4625 and +0.4625. This fixture is an exact arithmetic oracle, not a claim about a useful sample size or a production confidence interval.

## Required property-based tests

- Reordering queries does not change results when identity is stable.
- A cluster spanning multiple strata is never split and its single multiplicity is applied to all member queries.
- Adding the same constant to both arms for every query leaves paired deltas unchanged.
- Swapping control and treatment negates every delta and reverses/negates interval endpoints.
- Duplicating every independent query the same number of times leaves query-weighted point estimates unchanged; uncertainty behaviour must reflect the changed declared sampling design rather than pretending duplicated observations are independent when they share a cluster.
- A zero-effect paired dataset produces a zero delta interval.
- Every replicate's selected units satisfy cluster-membership-signature rules, preserve crossed clusters and use one cluster multiplicity across all their strata and both arms.
- All output values are finite and within mathematically valid metric bounds.

## Required simulation study

Execute exactly scenarios S01-S24 defined in §3.1 of phase-3-statistical-spec.md. Do not expand them into a Cartesian product and do not silently omit a scenario. The matrix has 24 scenarios: S01-S08 cover cluster counts 2/3/5/10/15/20/30/50 at ICC 0.00; S09-S16 cover the same counts at ICC 0.30; S17-S24 cover high-ICC, high-imbalance, two-stratum 4:1 and four-way language × query-type crossed structures, query-count, treatment-effect, near-boundary and paired-arm-dependence stress cases.

Use the exact continuous logistic-normal and S23/S24 binary-logistic paired generators, Gauss-Hermite calibration, cluster/query allocation rules, scenario parameters, Python 3.12.10 + NumPy 2.2.6 + an immutable ubuntu:24.04-based image (digest recorded in the manifest), PCG64DXSM raw-word/Box-Muller outer DGP plus Python MT19937/random-53 rejection-sampled inner bootstrap, canonical draw ordering, master seed and SHA-256 stream derivation in §3.1. Run 10,000 outer datasets per scenario and use the single inner-bootstrap count B selected by the mandatory CI-50 convergence pilot (smallest passing value from 2,000, 5,000 or 10,000 against the nested 20,000-reference stream). Do not hard-code 10,000 inner replicates for this coverage simulation. The 10,000-replicate default for a single production benchmark report in §3.2 is a separate setting and does not override pilot-selected B. Extend only a failing/inconclusive scenario to 50,000 outer datasets using the same stream derivation and subsequent replication indices. The maximum is 1,200,000 outer datasets; deterministic partitioning is allowed, but lowering the frozen outer or selected inner counts is not.

For each scenario report coverage numerator/denominator, empirical coverage, two-sided 95% Wilson interval, MCSE, bias, mean interval width, achieved control- and treatment-arm observed-scale ICCs, achieved bounded-scale arm correlation, calibration residuals, realized cluster-size/query allocation, generator and RNG versions, seed derivation, runtime, code commit and output hashes. A scenario passes only when empirical coverage and the entire Wilson interval lie within [0.93, 0.97]. If it does not pass or is inconclusive, extend it once to 50,000; if it still does not pass, retain the scenario's restriction. Never aggregate across scenarios to conceal a failure.

| CI-48 | Preregistered 24-scenario simulation reproducibility and coverage | Freeze the 24 scenario definitions, continuous logistic-normal plus binary-logistic DGPs, quadrature calibration, allocation rules, pinned RNG/seed derivation and coverage rule; verify `tests/fixtures/val008-bootstrap/dgp-shared-cluster-intercept-vectors.json` against independently calculated expected latent and bounded outcomes, including one shared Z_c per cluster and binary V draw ordering; verify the PCG64DXSM/Box-Muller golden vectors and use the approved inner-B pilot result and resource forecast; rerun from a clean environment | All 24 scenarios execute with 10,000 outer × the single pilot-selected B inner replicates (or the specified 50,000 outer extension); per-replication outputs and aggregate hashes reproduce; each scenario ID receives a terminal pass/not-validated/not-estimable status under the Wilson rule; failed/inconclusive regimes remain restricted and calibration failures are never omitted |
| CI-49 | PCG64DXSM/Box-Muller golden vector | Recompute S09 and S23 canonical seed inputs, SHA-256-derived seed integers and PCG64DXSM raw streams in pinned Python 3.12.10/NumPy 2.2.6 environment | Raw uint64 words, raw-stream SHA-256 and u52 mantissas match exactly; Box-Muller normal and binary uniform values match fixture tolerances; cursor positions and S23 V-control/V-treatment placement match |
| CI-50 | Inner-bootstrap convergence and compute pilot | Run 250 pilot outer datasets for S02, S09, S17, S19, S20, S21, S22, S23 and S24; one nested 20,000-replicate inner stream per dataset | Prefix endpoint errors at B=2,000/5,000/10,000 versus B=20,000 meet the per-scenario 95th-percentile and maximum endpoint-error thresholds; smallest passing B is frozen; throughput, wall/CPU time, peak memory and full-run resource forecast are recorded and accepted against EII's compute allocation; failed pilot or unapproved forecast blocks confirmatory simulation |
| CI-51 | Inner RNG audit trace | Execute Python MT19937 random53 rejection sampler with accepted and rejected candidates | Report u53 first/last values, total calls including rejects, rejection count, accepted index count, stream SHA-256 and canonical seed; replay yields identical trace |


| CI-52 | Equal-probability cluster sampling manifest | Construct two signature groups using seeded SRSWOR: group A N_A=100,n_A=10, pi_A=0.10; group B N_B=50,n_B=10, pi_B=0.20 | Within each group every cluster has the same pi_g=n_g/N_g; different common pi_g values between groups are accepted under the frozen conditional mixture; no duplicates in initial samples; frame, seed, group counts and selection traces replay exactly; the bootstrap samples n_g whole clusters with replacement within each group |
| CI-53 | Within-group unequal-probability sampling fail-closed | Supply a within-signature-group PPS manifest with unequal first-order pi values, plus an unknown-pi manifest; also supply a valid two-group SRSWOR manifest with pi_A != pi_B | PPS/unequal pi within a group and unknown pi are refused with an explicit unsupported-design reason; a valid manifest with common pi within each group but different common pi between groups is accepted under the fixed conditional-mixture target; no known weights are silently ignored or described as a finite-frame design correction |

| CI-54 | Conditional signature-group query-mixture weighting | Two groups share stratum h: group A has N_A=100,n_A=10 and exactly 2 planned/realized h-queries in each of its 10 sampled clusters (20 queries total; each cluster's two scores are 0 and 1); group B has N_B=50,n_B=10 and exactly 4 planned/realized h-queries in each of its 10 sampled clusters (40 queries total; all scores are 0.75). Freeze λ_A=20/60=1/3 and λ_B=40/60=2/3. | All clusters realize their stated signature and query count; group query means are A=0.5 and B=0.75; combine to 2/3 using original frozen λ and W_h in the point estimate and every replicate; verify it is not pooled using n_g/N_g, N_g or resampled query counts; independently sourced preregistered target λ is honored only with provenance |
| CI-55 | Superpopulation independence/exchangeability gate | Two nominal cluster IDs share an undeclared higher-level source/lesson/authoring dependency, then provide a declared independent-cluster fixture | Confirmatory interval is refused when residual dependence is undeclared/unmodelled; acceptance requires documented independence/exchangeability conditional on declared design variables or a separately validated higher-level resampling/model design |
| CI-56 | Post-selection nonresponse and full-frame restart | A selected cluster refuses after the original SRSWOR; to restart, apply the same eligibility/availability criteria, outreach/contact method and response window to every unit in the entire frame, then perform a complete new draw from the newly frozen frame | One-for-one post-selection replacement is refused and the original sample marked ineligible; restart passes only with a new full-frame screen, new immutable frame hash, discarded old sample, fresh seed and complete new SRSWOR before outcome/qrels/label/system-result inspection, using identical eligibility criteria, outreach/contact method and response window for selected and nonselected units |

| CI-57 | Planned-versus-realized membership-signature equality | Supply a valid cluster whose frozen planned signature is {en,sr} and realized queries span both; then cases with a missing stratum {en} and an extra stratum {en,sr,fr} | Exact set equality passes; missing or extra strata fail closed before qrels, labels, system outputs or outcomes; the cluster is never silently reassigned/split; repair is allowed only to the already frozen plan before outcomes, otherwise the confirmatory sample is ineligible |
## Integration acceptance

- A paired RetrievalComparison is accepted only when existing compatibility checks pass.
- Bootstrap consumes the stored per-query metric records and does not call a retriever.
- Control and treatment are sampled with the same cluster multiplicities in every replicate.
- The point estimate equals the current paired aggregate delta.
- The report carries course, manifest and qrels identity; provenance must be supplied from a validated manifest, not guessed from the comparison.
- The report identifies the finite-set score separately from a conditional superpopulation interval and records the sampling frame/assumptions.
- Pooled course outputs are descriptive only unless course weights and target estimand were predeclared.
- Recall/nDCG labels distinguish qrels-relative from exhaustive corpus judgments.
- A judged-negative block is distinguishable from an unjudged block.
- Official VAL-008 mode rejects legacy fixtures without explicit qrels completeness.
- Existing detailed evaluation and paired-comparison tests continue to pass unchanged.

## Review gate

Before a Phase 3 implementation is marked complete:
- a reviewer checks the estimand against the actual benchmark sampling process;
- a reviewer audits pairing and cluster/stratum sampling for accidental independence assumptions;
- a reviewer checks all exact fixture outputs independently;
- simulation coverage and Monte Carlo uncertainty are inspected;
- the generated report is reproduced from a clean environment;
- the review findings and resolution are recorded in the implementation PR.

A green test suite alone is not the review gate.

## Cross-stratum cluster fixture

Use `tests/fixtures/val008-bootstrap/cross-stratum-cluster-microfixture.json`. The two water-cycle clusters each contain one Serbian and one English query and therefore share the same membership signature. Draw the same number of whole clusters with replacement within that signature group. If `water-cycle-family-2` is selected twice, both `sr-water-2` and `en-water-2` must receive multiplicity two. Neither query may be split into a language-specific pseudo-cluster. Both arms must receive the exact same multiplicities. Other membership-signature groups are resampled separately, and fixed stratum weights are then applied.

The acceptance implementation must also reject confirmatory inference when any membership-signature group has fewer than two independent clusters, unless a separately specified certainty-unit design is implemented and validated. It must not silently fall back to query-level resampling.

## RNG rejection-boundary fixture

Use `tests/fixtures/val008-bootstrap/rng-rejection-boundary-vectors.json`. For N=2^53, n=10 and limit=(N//n)*n:
- u=limit-1 must be accepted and return 9;
- u=limit must be rejected;
- u=N-1 must be rejected;
- u=0 must be accepted and return 0.

The accepted integer set is exactly [0, limit). A helper that accepts u==limit fails CI-35 because it introduces modulo bias.
