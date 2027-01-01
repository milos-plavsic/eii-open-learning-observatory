# VAL-008 Phase 3 implementation checklist

Status: not implemented. Checkboxes are acceptance gates, not statements of completed work.

## A. Statistical API and core types

- [ ] Add immutable bootstrap configuration and result types in the dedicated statistics module.
- [ ] Define and validate confidence level, replicate count, seed, quantile method, RNG identity and supported resampling design.
- [ ] Require explicit seed for all published/confirmatory reports.
- [ ] Validate metric key/cutoff consistency, finite values and exact query pairing.
- [ ] Add an explicit qrels record separating judged_block_ids from relevant_block_ids, with qrels version/hash and exhaustive-versus-pooled completeness.
- [ ] Preserve backward compatibility for legacy expected_block_ids callers, but require explicit qrels coverage in official VAL-008 manifest mode.
- [ ] Reject unjudged blocks in evaluated top-k and reject paired arms with qrels identity/coverage drift.
- [ ] Keep the existing evaluator and paired-comparison APIs backward-compatible.
- [ ] Avoid a new mandatory runtime dependency; document and pin any optional numerical dependency if justified.
- [ ] Make the result JSON-serializable and include complete methodological provenance.

## B. Query and cluster resampling

- [ ] Implement query-level paired bootstrap for independent queries.
- [ ] Implement stratified cluster bootstrap using whole cluster-membership-signature groups; clusters may span query strata.
- [ ] Treat a missing cluster_id as query_id singleton only when no declared dependency grouping exists.
- [ ] Preserve cluster membership and repeated cluster draws; never deduplicate bootstrap samples.
- [ ] Preserve fixed original stratum weights.
- [ ] Derive a canonical stratum-membership signature for each cluster and resample whole clusters only within identical signature groups.
- [ ] Apply one cluster multiplicity to all queries in that cluster, across every represented stratum and both evaluation arms.
- [ ] Reject or mark confirmatory inference unavailable when a membership-signature group has fewer than two independent clusters; never split the cluster to bypass this gate.
- [ ] Fail closed or return an explicit non-estimable result for a membership-signature group with fewer than two independently sampled clusters.
- [ ] Report cluster counts, cluster-size distribution and small-cluster-count warnings.
- [ ] Encode the primary query-weighted estimand explicitly; document that each predeclared query variant receives equal within-stratum weight and clusters contribute in proportion to their frozen variant counts.
- [ ] Freeze variant-generation/allocation rules before outcome inspection; record excluded variants and cluster-by-stratum query counts.
- [ ] Report any equal-information-need-weighted sensitivity analysis separately from the primary query-weighted result.
- [ ] Emit machine-readable adequacy tiers for every membership-signature group: 1 non-estimable; 2–9 exploratory only; 10–19 restricted unless simulation-validated; 20+ eligible for consideration but not automatically adequate.
- [ ] Freeze the exact 24-scenario S01-S24 matrix, continuous logistic-normal DGP and S23/S24 binary-logistic DGP, including the four-way language × query-type crossed case; freeze its 64-point Gauss-Hermite calibration, cluster/query allocation and all scenario parameters before final benchmark outcomes. Verify the deterministic shared-cluster generator oracle at `tests/fixtures/val008-bootstrap/dgp-shared-cluster-intercept-vectors.json`, including the independently checked expected continuous/binary outcomes and one Z_c reused across each cluster. Verify `tests/fixtures/val008-bootstrap/pcg64dxsm-boxmuller-golden-vectors.json` in the pinned target runtime, including derived seed, raw PCG64DXSM words, u52 values, Box-Muller normals and binary-uniform cursor positions.
- [ ] Pin simulation tooling to Python 3.12.10, NumPy 2.2.6, an immutable ubuntu:24.04-based image digest and PCG64DXSM for the outer DGP and the production python-mt19937-random53-randbelow-v1 contract for inner bootstrap; implement raw-word to 52-bit open-interval DGP uniforms, canonical DGP draw order, Box-Muller normals, the 53-bit unbiased bootstrap randbelow helper, master seed 20261231 and SHA-256 domain-separated outer/inner stream derivation. Record outer PCG raw uint64 first/last/count/hash separately from inner Python RNG u53 first/last/count, rejections, accepted draws and stream hash; never describe Python random() values as raw MT19937 words.
- [ ] Run the 250-dataset × 9-scenario inner-B convergence pilot with 20,000 nested inner replicates per outer dataset across S02/S09/S17/S19/S20/S21/S22/S23/S24 (45 million pilot resamples); select the smallest passing B from 2,000/5,000/10,000 using the preregistered endpoint-error thresholds and record measured throughput, memory and full-run resource forecast.
- [ ] Record EII's approved compute allocation against the pilot forecast (projected CPU-hours, wall-clock range, worker count and peak memory) before confirmatory simulation; if resources are insufficient, optimize or partition without reducing frozen scenario, outer or selected inner counts.
- [ ] Run exactly 10,000 outer datasets per scenario and the single pilot-selected B inner bootstrap replicates per outer dataset; extend only a failing/inconclusive scenario to 50,000 outer datasets using the same deterministic seed sequence.
- [ ] Apply the per-scenario 95% Wilson coverage rule: empirical coverage and the entire Wilson interval must lie within 93%-97%; retain restrictions for any scenario still failing or inconclusive at 50,000.
- [ ] Report coverage numerator/denominator, Wilson interval, Monte Carlo SE, bias, mean interval width, achieved control- and treatment-arm observed-scale ICCs/arm correlation, calibration residuals, approved inner B and pilot resource forecast, realized allocations, versions, seeds, runtime, commit and output hashes; assign every scenario a terminal status and never omit a calibration failure or aggregate away a failing regime.
- [ ] Do not silently substitute query bootstrap for unavailable cluster bootstrap.

## C. Paired inference and intervals

- [ ] Apply identical sampled query/cluster multiplicities to control and treatment.
- [ ] Compute per-replicate treatment-minus-control differences from paired query-level values.
- [ ] Calculate percentile intervals with the predeclared type-7 quantile convention.
- [ ] Report arm estimates and paired-difference intervals separately.
- [ ] Cover Recall@k, Precision@k, hit rate@k, MRR@max_depth and binary nDCG@k.
- [ ] Keep the primary endpoint predeclared in the benchmark manifest.
- [ ] Report secondary metrics as descriptive unless multiplicity is controlled.
- [ ] Do not emit p-values, significant flags or single better/worse verdicts in this phase.
- [ ] Include warnings for poor/degenerate performance and inadequate independent clusters.

## D. Reproducibility and robustness

- [ ] Pin the RNG algorithm identity (python-mt19937-random53-randbelow-v1) and record runtime details.
- [ ] Use a custom unbiased randbelow helper over Python Random.random() 53-bit values, with limit=(2^53 // n)*n and strict acceptance u < limit; reject u >= limit.
- [ ] Add boundary tests for u=limit-1, u=limit and u=2^53-1.
- [ ] Prove same-seed reproducibility on all supported Python versions.
- [ ] Prove the source evaluation objects are not mutated.
- [ ] Add deterministic enumeration fixtures for known bootstrap distributions.
- [ ] Add property-based tests for interval bounds, pairing, row-order invariance and cluster integrity.
- [ ] Run a simulation study for coverage and interval width under independent and clustered data.
- [ ] Include unequal cluster sizes, imbalanced strata, few clusters, cross-stratum clusters and low-performance cases.
- [ ] Record simulation configuration, seeds and outputs.

## E. Reporting and governance

- [ ] Add a report format containing point estimates, lower/upper limits, paired deltas, sample sizes and provenance.
- [ ] Clearly distinguish the exact finite-benchmark score from conditional superpopulation sampling uncertainty.
- [ ] Record the eligible query-cluster frame, selection procedure and exchangeability/probability-sampling assumptions; label purposive-sample intervals as model-based stability analysis.
- [ ] For the confirmatory uniform-bootstrap branch, require SRSWOR within each mutually exclusive membership-signature group and verify common pi_g=n_g/N_g; retain frame hash, N_g, n_g, seed and selection trace.
- [ ] Freeze λ_{g|h} signature-group query-mass shares within each stratum (observed frozen query shares by default, or independently sourced preregistered target shares); compute group/stratum query-weighted ratio means separately and combine using the original λ and W_h in every replicate. Never derive group-mixture weights from n_g/N_g or resampled query counts.
- [ ] Require independent/exchangeable cluster units within and across signature groups conditional on the declared course/release and design variables; refuse confirmatory inference when residual shared-source/lesson/authoring dependencies remain unmodelled, unless a separately validated higher-level design is used.
- [ ] Freeze each frame unit's planned membership signature before SRSWOR and require exact equality with the realized sorted query-strata signature after authoring but before qrels/labels/system outputs/outcomes; reject missing or extra strata without post-selection reassignment or splitting.
- [ ] Fail closed for unequal/unknown inclusion probabilities within a signature group, within-group PPS or nonresponse/replacement that breaks within-group equal probability; allow different common pi_g values between groups under the frozen conditional-mixture target.
- [ ] Prohibit one-for-one replacement after selection; allow restart only after the same documented eligibility/availability criteria, outreach/contact method and response window across the entire frame, a new frozen frame hash, discarding the whole previous draw, a fresh seed and full SRSWOR before outcomes are inspected.
- [ ] Record whether fixed stratum weights are observed benchmark shares or independently sourced, preregistered target-population shares.
- [ ] Fail closed when any evaluated top-k item is unjudged.
- [ ] Distinguish judged-negative from unjudged in the qrels model.
- [ ] Label Recall@k and nDCG@k as qrels-relative unless the full course collection is exhaustively judged for each query.
- [ ] Require explicit manifest and qrels provenance for every frozen/publishable inference report.
- [ ] Record pool construction, audit coverage and qrels version.
- [ ] State that bootstrap intervals do not correct invalid labels or course-selection bias.
- [ ] Add docs and examples without claiming real-course quality before empirical evaluation.

## F. Parallel workstream B: real-course collection

- [ ] Identify candidate course releases and confirm EII's right to use each release for research and publication.
- [ ] Exclude learner records, grades, submissions, identifiers, private communications and other personal data.
- [ ] Define subject, level, language and course inclusion criteria before collection.
- [ ] Snapshot course materials and record release IDs, hashes, language, licence/permission and collection date.
- [ ] Define an eligible information-need-cluster frame within selected course/strata before system evaluation.
- [ ] For the confirmatory branch, select clusters by SRSWOR within each predeclared signature group; record N_g, n_g, common within-group pi_g=n_g/N_g and the auditable random selection trace; allow pi_g to differ between groups only under the frozen conditional-mixture estimand.
- [ ] Reject within-group PPS or unequal/unknown first-order inclusion probabilities within a signature group, and nonresponse-altered samples that break within-group equal probability; permit different common pi_g values between groups only under the frozen conditional-mixture target. Route purposive samples only to the separately labelled model-based stability branch when exchangeability is defensible.
- [ ] Record when the sample is purposive/convenience and restrict bootstrap claims to model-based stability intervals.
- [ ] Define query-elicitation sources and prevent use of test queries in system tuning.
- [ ] Create stable query IDs, strata and dependency cluster IDs; keep translations/paraphrases of one information need in the same cluster even when they cross strata.
- [ ] Define candidate systems and fixed pool depth before assessors see results.
- [ ] Add a random out-of-pool audit sample to investigate pool incompleteness.
- [ ] Prepare a collection manifest and review it before any benchmark freeze.
- [ ] Complete a course-level data-governance record before ingestion or assessor access: roles/purpose, rights and lawful authority, privacy screening/DPIA where applicable, approved storage/jurisdiction, least-privilege access, encryption/logging, recipient controls, retention/deletion, incident/request handling and release review.
- [ ] Record data-owner and privacy/legal approvals against the exact course-release hash; quarantine any source with unresolved rights or privacy approval.
- [ ] Define retention periods and deletion verification for source snapshots, working copies, assessor exports, derived artifacts and backups before collection.
- [ ] Do not mark this workstream complete until corpus permissions, snapshots, queries and pool coverage are reviewed.

## G. Parallel workstream C: independent relevance labeling

- [ ] Approve a binary v1.0 relevance rubric before production labeling.
- [ ] Recruit two independent assessors per query-document pair and an adjudicator.
- [ ] Record subject and language competence and conflicts of interest.
- [ ] Train assessors on a separate calibration set.
- [ ] Blind assessors to system identity, arm and ranking position.
- [ ] Randomize candidate-document order and retain assignment logs.
- [ ] Capture two original judgments; never overwrite disagreement with the adjudicated value.
- [ ] Calculate raw agreement, Cohen's kappa and class-specific agreement before adjudication.
- [ ] Define positive and negative agreement as 2a/(2a+b+c) and 2d/(2d+b+c), respectively; report contingency counts, N, marginal prevalences and raw agreement.
- [ ] Report undefined agreement statistics as NA with denominator/degeneracy reason; calculate only from original independent judgments, never adjudicated labels.
- [ ] State the uncertainty method and resampling unit for agreement intervals; account for pairs clustered within queries.
- [ ] Ensure both assessors are individually competent in the languages needed for each pair.
- [ ] Review low-agreement languages/strata and revise the rubric only before final freeze.
- [ ] Adjudicate disagreements with a reason code and immutable audit trail.
- [ ] Freeze final binary qrels with assessor protocol/version and hashes.
- [ ] Do not mark this workstream complete until a reviewer checks label provenance, agreement and adjudication records.

## H. VAL-008 v1.0 freeze and closure

- [ ] Freeze course release snapshots, query set, qrels, strata, clusters, candidate pool, metric configuration and code revision in one manifest.
- [ ] Hash every frozen artifact and record a manifest version.
- [ ] Separate development queries from final evaluation queries.
- [ ] Run the final evaluation once against the frozen manifest and archive the raw evidence.
- [ ] Publish course- and language-stratified metrics, paired glossary-ablation effects and confidence intervals.
- [ ] Complete independent methodological and technical review.
- [ ] Confirm all closure evidence in issue #7 and link each evidence artifact.
- [ ] Close VAL-008 only after an explicit closure review. Graded relevance remains a separately scoped extension.
