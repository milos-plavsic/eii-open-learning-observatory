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

**Conditional superpopulation estimand.** A bootstrap interval may be reported only for a declared conditional mixture of hypothetical information-need-cluster populations, one population for each canonical membership-signature group g, generated under the same frozen query-elicitation process and conditional on the selected course release(s), retrieval configurations, relevance rubric and declared query strata. The eligible frame's information-need clusters within each signature group are assumed to be independent and exchangeable realizations from a hypothetical group-specific population F_g, conditional on those fixed course/release and design variables; the same conditional independence is required across signature groups. The SRSWOR draw selects a subset from that realized finite frame; it is not itself the source of the superpopulation assumption. The information-need cluster is the highest independent unit represented by this bootstrap. If nominally distinct cluster IDs share an unmodelled source, lesson, teacher/class, authoring event or other higher-level cause that induces residual dependence, they are not independent bootstrap units. Either define and validate a different higher-level resampling/model design or do not report a confirmatory percentile interval. Do not infer independence merely from distinct cluster IDs.

The group-mixture target is explicitly conditional on frozen signature-group query-mass shares within each stratum. It does not estimate the natural signature-group mix in the full eligible frame when group sampling fractions or query masses differ. The interval generalises only to repeat clusters within each represented signature group, combined using the fixed conditional group shares below; it does not claim representativeness of an unobserved full-frame mixture or unselected courses.

**Weighting decision: query-weighted is the primary v1.0 estimand, not equal-information-need weighting.** Each eligible query variant receives equal weight within its declared query stratum. For signature group g and stratum h, let Q_{g,h} be the number of frozen query variants observed in that group/stratum cell. Define the default fixed group share
\[
\lambda_{g|h}^{obs}=\frac{Q_{g,h}}{\sum_{g'\in G_h}Q_{g',h}},
\]
where G_h is the set of membership-signature groups containing stratum h. Freeze this share from the original observed sample before resampling. Let W_h be the fixed query-stratum weight declared below. Within each group/stratum cell define the query-weighted mean
\[
\widehat\mu_{a,g,h}=\frac{\sum_{c\in S_g}\sum_{q\in Q_{c,h}}Y_{a,cq}}{\sum_{c\in S_g}|Q_{c,h}|}.
\]
The primary conditional-mixture estimator is
\[
\widehat\theta_a^{cond}=\sum_h W_h\sum_{g\in G_h}\lambda_{g|h}^{obs}\widehat\mu_{a,g,h}.
\]
For precision, if C is a random information-need cluster drawn from the conditional group population F_g, define T_{a,h}(C)=sum_{q in Q_{C,h}}Y_{a,Cq} and M_h(C)=|Q_{C,h}|. The group/stratum superpopulation mean is the query-weighted ratio μ_{a,g,h}=E_{C~F_g}[T_{a,h}(C)]/E_{C~F_g}[M_h(C)], not the unweighted expectation of a cluster's per-query mean. The finite-sample estimate is the corresponding ratio of summed query scores to summed query counts over selected clusters. The same ratio applies to paired treatment-minus-control by replacing Y with the per-query paired difference. For each h, lambda_{g|h} must be nonnegative and sum to one over the represented G_h. An external target lambda may assign positive weight only to groups with an estimable group/stratum cell; otherwise the interval is unavailable.

This nested weighting reproduces the query-weighted aggregate of the frozen observed benchmark while making the between-signature-group mixture explicit. It answers: “How well does the system serve a randomly selected query formulation under the frozen observed signature-group and query-stratum mix, while allowing clusters to vary within each group?” It does not estimate the full eligible frame’s natural signature-group mixture when sampling fractions differ. An alternative between-group mixture may be used only when external target query-mass shares λ_{g|h}^{target} are independently sourced and preregistered before evaluation; those shares replace λ^{obs} in the point estimator and every bootstrap replicate. Frame cluster counts N_g alone are not query-mass shares when query variants per cluster differ. Equal-information-need weighting remains a separately labelled sensitivity analysis, not a substitute for the primary query-weighted result.

To prevent accidental query multiplication from changing the target, the query-elicitation protocol must define, before outcomes are inspected, the permitted variant types and a fixed generation/allocation rule per information need and stratum. Record every eligible and retained variant, including excluded variants and reasons. Do not add paraphrases, translations or query variants selectively after seeing system results. The manifest must report the distribution of query counts per cluster and per cluster-stratum cell. A sensitivity analysis that gives each information-need cluster equal total weight may be reported separately when the design supports it, but it must not replace the preregistered query-weighted primary result or be described as the same estimand. It does not generalise to unselected courses, all education, all learners, or languages/subjects absent from the sampling frame.

**Probability-sampling design supported by the Phase 3 v1 uniform cluster bootstrap.** Define and freeze an eligible information-need-cluster frame within each selected course before system evaluation. Assign every eligible cluster exactly one canonical stratum-membership signature, making the signature groups mutually exclusive and exhaustive over the eligible frame. Within each group g, the only probability design supported by this implementation is simple random sampling without replacement (SRSWOR): from a frame containing N_g eligible clusters, select exactly n_g clusters so every cluster in that group has the same first-order inclusion probability pi_g=n_g/N_g. Before selection, freeze each frame unit's planned query-stratum set/signature and the query-authoring feasibility rule. Selection must use a reproducible, preregistered random procedure before query variants, relevance labels or system outcomes are authored or inspected. After authoring, validate exact planned-versus-realized signature equality before any outcomes are inspected. No probability-proportional-to-size (PPS) or unequal first-order inclusion probabilities within a signature group are supported by the uniform bootstrap in this version. The common probability pi_g may differ between signature groups because the target conditions on frozen lambda_{g|h} shares. Adaptive selection, convenience substitution and per-cluster unequal response weighting are also unsupported.

Record, for every signature group, the immutable frame ID/hash, N_g, planned and realized n_g, the full random selection order or an auditable selection trace, RNG/algorithm/version/seed, the common within-group pi_g, selected cluster IDs and disposition of every nonselected frame unit. Different groups may have different pi_g=n_g/N_g. The current interval conditions on the observed n_g and on the fixed group-mixture shares λ_{g|h} and stratum weights W_h; it therefore does not recover the eligible frame’s natural signature-group mixture or estimate a design-based pooled finite-frame mean. No cluster inverse-probability weights are needed for the declared conditional-mixture target because group means are estimated separately and combined using the preregistered λ_{g|h}; this is not a claim that unequal sampling fractions across groups are ignorable for a different target.

Assess course rights, source availability and cluster eligibility for every frame unit before the selection draw, using the same documented frame-wide rule regardless of whether a unit is later selected. Freeze the eligible frame and its hash, then draw the sample. Author query variants only after the underlying information need has been selected, preserving the planned signature. Cluster IDs represent independently selected information needs; translations, paraphrases and repeated formulations are observations nested within the same cluster.

**No post-selection replacement.** Once the SRSWOR draw has been made, do not replace, redraw or top up an unavailable, declining or nonresponding selected cluster individually. Attempt to obtain the originally selected cluster under the approved collection procedure. If it remains unavailable or refuses, retain its selected/nonresponse disposition in the manifest and mark the confirmatory equal-probability sample ineligible; report descriptive results or use a separately preregistered and validated nonresponse method. The only permitted restart is a complete reset before any benchmark query outcomes, qrels, assessor labels or system results are inspected: apply a uniform availability/eligibility screen to every unit in the entire original frame (selected and nonselected alike), freeze a new eligible frame and hash, discard the entire original draw and sample, generate a fresh selection seed, and perform a new SRSWOR draw from scratch. A selected-unit-specific refusal cannot by itself justify deleting that unit and replacing only it.

**Unsupported sampling designs fail closed.** A sample with unequal first-order inclusion probabilities within any signature group (including within-group PPS), unknown inclusion probabilities, undocumented/adaptive selection or nonresponse-driven unequal selection within a group must not be passed to the unweighted uniform cluster bootstrap for a confirmatory interval. Different common probabilities pi_g between groups are permitted under the frozen conditional-mixture estimand and are not, by themselves, an unsupported unequal-probability design. Do not silently ignore known inclusion probabilities or pretend the ordinary bootstrap is a design-based correction. Such a design requires a separately specified weighted/survey-design estimator, matching variance procedure and new simulation/acceptance validation; that work is outside VAL-008 Phase 3 v1. A purposive/convenience sample remains a separate model-based stability branch only when exchangeability of observed clusters is defensible and explicitly documented; it is not the equal-probability branch and must not be described as design-based or population-representative. If neither the equal-probability design nor a defensible model-based exchangeability assumption holds, report finite-benchmark point estimates without an inferential interval.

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

**Planned-versus-realized membership-signature gate.** Before SRSWOR, freeze and store each eligible frame unit's `planned_signature` as the canonical sorted set of query strata its query-authoring plan will realize. After query variants are authored—but before qrels, assessor labels, system outputs or metric outcomes are inspected—recompute `realized_signature` from the actual query records as the canonical sorted set of distinct strata represented. Require exact set equality, including no missing or extra strata. The selected cluster remains in its originally sampled group; never silently reassign or split it after selection. A mismatch fails closed for confirmatory inference. The query plan may be completed/corrected to its already frozen planned signature before outcome inspection; if it cannot be realized exactly, the confirmatory sample is ineligible. Any redesign of the frame or planned signatures requires the full-frame restart and fresh complete SRSWOR defined in the collection protocol. Record both signatures, the comparison result and the timestamp/order evidence showing the check preceded all outcomes.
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
4. Confirm the sampling manifest declares equal-probability SRSWOR within each signature group, with common pi_g=n_g/N_g. For the conditional superpopulation percentile bootstrap, within each membership-signature group sample with replacement the same number n_g of whole clusters as originally observed in that group, uniformly over the observed n_g clusters. This bootstrap is conditional on the observed signature-group counts; it is not a finite-frame design-based estimator and does not use PPS or unequal-inclusion weights within a signature group. Fail closed for a confirmatory interval if the manifest records unequal or unknown inclusion probabilities within any group. Different common pi_g values between groups are permitted only because lambda_{g|h} fixes the conditional mixture. Do not sample query rows separately within a cluster.
5. Apply each selected cluster's multiplicity to every query in that cluster, across all represented strata and both treatment arms.
6. Within each replicate and each group/stratum cell (g,h), compute the query-weighted ratio of resampled query metric total to resampled query count using whole-cluster multiplicities. Combine group/stratum cell estimates using the original frozen λ_{g|h}^{obs} shares (or independently sourced preregistered λ_{g|h}^{target}) and fixed W_h stratum weights. Never recalculate λ from resampled query counts; doing so would change the target mixture between replicates.
7. Calculate treatment-minus-control from the same sampled cluster multiplicities and fixed stratum weights.
8. Repeat for the configured number of replicates and calculate percentile intervals.

This is a project-specific stratified cluster bootstrap over cluster-membership signatures. Its probability-sample branch assumes SRSWOR with equal first-order inclusion probability within each mutually exclusive signature group and then uses a uniform with-replacement bootstrap conditional on the observed group sample sizes. Different groups may have different sampling fractions because the target explicitly conditions on the frozen query-mass mixture λ_{g|h}; group-specific query-weighted means are estimated separately and combined using those fixed shares. This is not an estimate of the eligible frame's natural group mixture or a design-based pooled finite-frame mean. It also assumes independent/exchangeable clusters within and across signature groups conditional on the specified course/release and design variables. Higher-level residual dependencies not captured by cluster_id invalidate this v1 bootstrap unless a separately validated higher-level method is supplied. It preserves cross-stratum dependence: translated or paraphrased query families move together, while group/stratum estimates remain defined and fixed group/stratum weights are applied in every replicate. It does not split a cluster to satisfy a language or query-type stratum. The signature-group design is not treated as a generic off-the-shelf survey bootstrap; its empirical coverage must be tested under crossed language/query-type clusters, heterogeneous cluster sizes and imbalanced signature groups before confirmatory use.

A membership-signature group containing fewer than two independently sampled clusters is non-estimable for a confirmatory cluster-bootstrap interval. Fail closed for the confirmatory interval or explicitly return it as unavailable with the affected signature and stratum counts. Do not split its clusters, silently fall back to query-level resampling, or pretend that repeated copies of a single cluster provide independent information. Report the number of independent clusters per signature and a warning for small group counts. Twenty clusters per signature is a planning heuristic for caution, not a universal mathematical sufficiency threshold. Adequacy must be assessed from the sampling frame, cluster sizes and simulation/pilot work.

**Operational small-group policy for the initial implementation.** Report independent cluster count for every membership signature, not merely query count. Apply these conservative default tiers to confirmatory use:
- **1 cluster:** non-estimable; no interval.
- **2–9 clusters:** exploratory/stability interval only; suppress confirmatory interpretation.
- **10–19 clusters:** high-uncertainty warning; confirmatory use is permitted only if the exact signature-size and dependence regime is covered by the preregistered simulation validation and meets its coverage criterion.
- **20 or more clusters:** eligible for consideration, not an automatic adequacy pass; simulation coverage, cluster-size imbalance, stratum composition and the declared estimand must still be checked.

These are operational guardrails, not universal mathematical cutoffs. The implementation must expose the tier and reason in machine-readable output and human-readable reports. It must never upgrade a group solely because the number of bootstrap replicates is large.

#### Preregistered simulation design and decision rule

This is a finite validation design for the specified paired, stratified cluster percentile bootstrap. It is not a claim of universal coverage. Freeze this plan, its code, software versions and master seed before inspecting final VAL-008 benchmark outcomes. Never tune the generator, scenario selection, bootstrap variant or decision thresholds against the final benchmark.

**A. Exact bounded data-generating process**

The primary continuous-outcome family generates query-level metric values in [0,1] with a paired logistic-normal random-intercept model. For cluster c, query q and arm a in {0,1}:

\[
Y_{cqa}=\operatorname{logit}^{-1}(\alpha_a+\sigma_c Z_c+\sigma_e U_{cqa})
\]

where Z_c is one standard-normal draw per cluster, and E_cq, E_cq0 and E_cq1 are independent standard-normal draws per query, except for the explicitly shared terms below. The same Z_c is reused unchanged for every query in cluster c and for both arms. It is never redrawn inside the query loop.

\[
U_{cq0}=\sqrt{\rho_p}E_{cq}+\sqrt{1-\rho_p}E_{cq0},\quad
U_{cq1}=\sqrt{\rho_p}E_{cq}+\sqrt{1-\rho_p}E_{cq1}.
\]

Set sigma_e=1. The common cluster intercept creates within-cluster dependence. The shared query innovation creates paired-arm dependence. The three latent paired-residual correlation levels are exactly rho_p=0.25, 0.75, 0.95; report the achieved Pearson correlation on the bounded Y scale as a diagnostic, not as a replacement for these latent settings. The scenario's target observed-scale ICC is calibrated on the control arm only, using alpha_0 and mu_0. The treatment arm shares the calibrated sigma_c but has its own alpha_1 and marginal mean mu_1; its observed-scale ICC is therefore not assumed to equal the target and must be calculated and reported separately. For each arm a, define ICC_a=Var_Z(E_U[Y_a|Z]) / Var_(Z,U)(Y_a), evaluated using that arm's calibrated alpha_a and marginal mean.

For each trial value of sigma_c, solve alpha_0 by bisection on [-20,20] so that the marginal mean of arm 0 equals its declared control mean, using absolute mean tolerance 1e-12 and at most 200 iterations; then evaluate the observed-scale ICC at that calibrated alpha_0. Solve sigma_c >= 0 by outer bisection on [0,8] so that the ICC equals its target, using absolute ICC tolerance 1e-8 and at most 200 iterations. For target ICC 0.00, set sigma_c=0 exactly and solve alpha_0 once. Define that ICC as Var_Z(E_U[Y|Z]) / Var_(Z,U)(Y). Generate the 64-point Gauss-Hermite nodes and weights with numpy.polynomial.hermite.hermgauss(64), transform Hermite nodes x_i to standard-normal nodes sqrt(2)*x_i and divide Hermite weights by sqrt(pi). Serialize the ordered nodes followed by weights as little-endian float64 and record the SHA-256 hash of those bytes. Use the same node/weight normalization and double-precision arithmetic in every implementation. Use a fixed bisection tolerance of 1e-8 on ICC and a maximum of 200 iterations. If the target cannot be bracketed on sigma_c in [0,8], mark the scenario not estimable and do not substitute another generator. Solve alpha_1 by the same quadrature/bisection procedure to target treatment mean mu_1=mu_0+Delta. All declared means are chosen so that mu_1 is in [0.01,0.99]; no clipping or truncation of generated Y values is permitted. The logistic transform itself supplies the [0,1] bound. Report achieved marginal means, control-arm achieved ICC and treatment-arm achieved ICC separately, achieved bounded-scale arm correlation and calibration residuals for every scenario. Only the control-arm ICC is compared with the scenario target.

**Binary outcome family.** For scenarios explicitly marked binary-logistic, use the same latent linear predictor and set p_cqa=logit^{-1}(alpha_a+sigma_c Z_c+sigma_e U_cqa), then draw Y_cqa as Bernoulli(p_cqa) using an independent outer-DGP uniform V_cqa (Y=1 iff V<p). For each trial sigma_c, re-solve alpha_0 on [-20,20] to the declared marginal success probability using the same 1e-12 mean tolerance and 200-iteration limit; then calibrate sigma_c on [0,8] to the control-arm observed binary ICC Var_Z(E_U[p_0|Z])/[mu_0(1-mu_0)] using the same 1e-8 ICC tolerance and 200-iteration limit. Use the same 64-point quadrature. Use independent V values for the two arms; the shared E_cq term supplies paired dependence. Calibrate alpha_1 to mu_1 as for the continuous family. The treatment arm uses the same sigma_c but its own alpha_1 and marginal mean; calculate and report its achieved binary ICC Var_Z(E_U[p_1|Z])/[mu_1(1-mu_1)] separately. Only the control-arm ICC is compared with the scenario target. S23 and S24 use this binary family; all other scenarios use the continuous family.

These two families validate continuous bounded metric-like outcomes and binary query-level metrics under the stated shared random-intercept model. They do not validate arbitrary beta distributions, heavy-tailed cluster effects, multiple random-effect levels or every possible retrieval metric distribution. Those remain outside the validated envelope unless added in a separately versioned study.

**Canonical DGP draw order and deterministic fixture.** For each independent stream, traverse signature groups in canonical sorted order and clusters by stable sorted cluster ID. For each cluster, draw exactly one Z_c first and retain it for the entire cluster. Then traverse that cluster's query IDs in sorted order; for each query draw E_cq, E_cq0 and E_cq1 in that order. For binary-family scenarios, immediately after those three query-level normal variates draw V_cq0 and then V_cq1. Do not draw a new Z_c per query. The phrase “four normal variates” is not applicable per query: there is one cluster-level normal variate per cluster and three query-level normal variates per query. The Box-Muller routine consumes uniform pairs for each requested normal; it returns the cosine variate and discards the paired sine variate. The deterministic oracle at `tests/fixtures/val008-bootstrap/dgp-shared-cluster-intercept-vectors.json` supplies fixed latent variates and expected continuous/binary outputs for two clusters with two queries each. It verifies that each cluster intercept is reused across its queries, that the two clusters use distinct intercepts, and that arm/query ordering is preserved. It is a generator-level deterministic fixture, not a simulation coverage result or a substitute for the pinned-PRNG golden vectors.

**B. Fixed cluster-size and query-allocation rules**

A scenario's n is the number of independently generated clusters per membership-signature group. Do not count queries as independent clusters. Use these exact query counts per cluster:

- equal-4: every cluster has 4 queries.
- equal-5: every cluster has 5 queries.
- equal-8: every cluster has 8 queries.
- moderate: for cluster index i starting at zero, use the repeating vector [2, 3, 4, 5, 6].
- high: for n=2 use [1, 5]; for n>=5 use the repeating vector [1, 1, 1, 1, 5]. Values n=3 and n=4 are unsupported for this named pattern and must be rejected rather than extrapolated.

For a repeating vector, take its first n entries and repeat from the beginning as needed. These are deterministic allocations, not random draws. Report the realized mean, standard deviation and coefficient of variation of cluster query counts. The labels moderate/high are names for these fixed patterns, not claims that the CV is exactly 0.5/1.0 for every n.

For a one-stratum signature, all queries belong to stratum A. For two disjoint signatures, group A clusters contain only stratum A and group B clusters contain only stratum B, with n clusters in each group. For a balanced two-stratum crossed signature, every cluster contains both A and B queries; assign the first ceil(m_c/2) queries to A and the remainder to B. For the four-way language × query-type crossed signature, every cluster contains exactly two queries in each of the four declared joint cells, for eight queries per cluster. For the 4:1 crossed stress case, use exactly five queries per cluster and assign four to A and one to B in every cluster. This gives an exact 4:1 aggregate share while preserving each cluster across all represented strata. Use fixed observed query-share weights in every bootstrap replicate. The same generated query identities, cluster IDs, strata and outcomes are used for both arms.

**C. Bounded 24-scenario matrix**

Run exactly the following 24 scenarios. The first 16 form the core size-by-dependence grid. The final eight are targeted stress cases; they deliberately test selected interactions rather than the unrestricted Cartesian product of every factor.

| IDs | Outcome family | n clusters per signature group | Target ICC | Cluster/query pattern | Signature / strata | Control mean | rho_p | Treatment effect Delta |
|---|---|---:|---:|---|---|---:|---:|---:|
| S01-S08 | continuous-logit-normal | 2, 3, 5, 10, 15, 20, 30, 50 respectively | 0.00 | equal-4 | one signature, one stratum | 0.50 | 0.75 | 0.00 |
| S09-S16 | continuous-logit-normal | 2, 3, 5, 10, 15, 20, 30, 50 respectively | 0.30 | equal-4 | one signature, one stratum | 0.50 | 0.75 | 0.00 |
| S17 | continuous-logit-normal | 2 | 0.60 | high | two disjoint signatures; balanced shares | 0.50 | 0.75 | 0.00 |
| S18 | continuous-logit-normal | 5 | 0.60 | high | two disjoint signatures; balanced shares | 0.50 | 0.75 | 0.00 |
| S19 | continuous-logit-normal | 10 | 0.60 | equal-5 | crossed A/B signature; 4:1 shares | 0.50 | 0.75 | 0.00 |
| S20 | continuous-logit-normal | 20 | 0.60 | equal-8 | four-way crossed language × query-type signature; balanced 1:1:1:1 shares | 0.50 | 0.75 | 0.00 |
| S21 | continuous-logit-normal | 5 | 0.10 | moderate | one signature, one stratum | 0.50 | 0.75 | +0.05 |
| S22 | continuous-logit-normal | 20 | 0.10 | exactly 8 queries/cluster | one signature, one stratum | 0.50 | 0.75 | -0.05 |
| S23 | binary-logistic | 10 | 0.30 | equal-4 | one signature, one stratum | 0.05 | 0.25 | 0.00 |
| S24 | binary-logistic | 10 | 0.30 | equal-4 | one signature, one stratum | 0.95 | 0.95 | 0.00 |

In S22, exactly eight means eight, not a range. The S17-S20 signature groups each contain n independently generated clusters; where two disjoint groups are specified, the total cluster count is 2n. The 4:1 and four-way crossed allocations are constructed at query level while preserving every cluster's shared identity across all represented strata.

This design covers all eight cluster-count levels at ICC 0 and 0.30, adds high-dependence, two-stratum 4:1 and four-way language × query-type crossed stress cases, varies query counts, and includes near-boundary binary control means, paired-arm dependence and nonzero paired effects. It does not estimate every interaction. Confirmatory interpretation is restricted to the tested scenario and its exact design settings; do not interpolate to untested combinations merely because neighboring cells passed.

**D. Replications, random-number generation and stream derivation**

Run 10,000 outer datasets for each of S01-S24 (240,000 total). Keep the per-scenario outer replication count fixed; only the coverage rule in section E may extend a scenario to 50,000 (maximum 1,200,000 outer datasets across all 24 scenarios). The number of **inner bootstrap replicates per outer dataset** is selected once by the mandatory convergence pilot below; it is not automatically 10,000. The selected inner count is held constant across all 24 scenarios and all outer datasets. Do not reduce outer or selected inner counts to fit a time budget; partition by scenario and replication range if parallel execution is needed.

**Inner-bootstrap convergence and compute-feasibility pilot (mandatory before confirmatory simulation).** Run 250 pilot outer datasets for each of S02, S09, S17, S19, S20, S21, S22, S23 and S24 (2,250 pilot datasets total). These cover the zero-ICC/small-cluster case, smallest nonzero-ICC cluster group, high ICC and cluster-size imbalance, 4:1 and four-way crossed strata, and both binary boundary regimes. For each pilot outer dataset, generate one 20,000-replicate inner bootstrap stream. Using nested prefixes from that same stream, compute type-7 percentile endpoints at B=2,000, 5,000, 10,000 and 20,000. Do not generate independent streams for different B values: prefix nesting is required for a paired endpoint-convergence comparison.

For each pilot scenario and each candidate B in {2,000, 5,000, 10,000}, calculate, across its 250 pilot datasets, the absolute lower-endpoint error and absolute upper-endpoint error relative to the B=20,000 reference interval. For each outer dataset take the maximum of those two errors. A candidate B passes only when, in every one of the nine pilot scenarios, the type-7 95th percentile of that maximum endpoint error is <=0.002 on the metric scale and the maximum endpoint error among the 250 pilot datasets is <=0.005. Select the smallest passing B and use it for every production simulation scenario. If no candidate passes, stop: do not begin confirmatory coverage simulation; optimize/vectorize the implementation or version the simulation policy and rerun the pilot with a larger reference B. Do not silently fall back to 10,000 or report a failed pilot as adequate.

The pilot must also record wall-clock time, CPU time, bootstrap replicates/second, outer datasets/second, peak resident memory, worker count, CPU architecture, OS/container digest, Python/NumPy versions and scenario-level timing distribution. Estimate nominal production work as 240,000 × selected B inner resamples and worst-case extension work as 1,200,000 × selected B. Translate measured pilot throughput into expected wall-clock and CPU-hour ranges for the actual allocated worker count. EII must record its available compute allocation and accept the forecast before launching the full simulation. If the forecast exceeds available resources, optimize or partition execution without lowering preregistered sample sizes. The pilot has 2,250 × 20,000 = 45,000,000 inner resamples; this is a bounded feasibility exercise, not a coverage-validation result.

The pilot uses separate domain-separated stream labels pilot-outer-dgp and pilot-inner-bootstrap; pilot seeds and outputs must never be reused as confirmatory production replications. Production streams retain labels outer-dgp and inner-bootstrap. The selected B, pilot scenario results, endpoint-error quantiles and resource forecast must be frozen in the simulation run manifest before confirmatory simulation.

Pin the simulation environment to Python 3.12.10 and NumPy 2.2.6 in an immutable container image based on ubuntu:24.04; record the exact image digest in the frozen run manifest and do not rely on a mutable tag. Use NumPy PCG64DXSM only for the outer DGP stream. Do not use default_rng, global random state, SeedSequence.spawn, or implementation-dependent distribution samplers. Obtain raw 64-bit words from PCG64DXSM.random_raw; convert each raw uint64 word to an open-interval 52-bit uniform by setting u52=(word >> 12) and u=(u52+0.5)/2^52. This 52-bit midpoint mapping is exactly representable in binary64 and stays strictly inside (0,1), including at both endpoints. Generate standard normals only with the specified Box-Muller transform, consuming uniforms in pairs: sqrt(-2*ln(u1))*cos(2*pi*u2); discard the paired sine value. For the inner bootstrap stream, use the same production RNG contract as the implementation: create Python random.Random(), call rng.seed(seed_int, version=2), use its MT19937 stream, and apply the custom unbiased randbelow helper over random() 53-bit values. Draw DGP variables in canonical order: sorted signature groups, then sorted cluster IDs. For each cluster draw exactly one Z_c before entering its query loop and reuse it for every query and both arms. Then traverse sorted query IDs within that cluster and draw E_cq, E_cq0 and E_cq1 in that order; for binary-family scenarios draw V_cq0 and V_cq1 immediately afterwards. Use the same pinned quadrature routine for all calibration and the same Box-Muller routine for all generated normal variates. Pin NumPy, Python patch version, operating-system image and quadrature-node file hash in the run manifest.

Use master seed 20261231. For each stream, derive a 128-bit integer seed as the first 16 bytes, interpreted big-endian, of SHA-256 over the UTF-8 bytes of this exact canonical string:
VAL008-SIM-v1|master=20261231|<scenario_id>|<outer_replication>|<stream_label>
where scenario_id is S01 through S24, outer_replication is a zero-based decimal integer with no leading zeroes, and stream_label is exactly one of outer-dgp, inner-bootstrap, pilot-outer-dgp or pilot-inner-bootstrap. Initialize a fresh PCG64DXSM instance from the outer-dgp seed and a fresh rng = random.Random() instance followed by rng.seed(seed_int, version=2) for the inner-bootstrap seed. The two streams must never share state. For bootstrap cluster selection, sort signature groups by canonical signature and clusters by stable cluster ID; let N=2^53 and limit=floor(N/n)*n. For each draw, set u=floor(rng.random()*N), reject u>=limit, and return u mod n. Draw each group's original number of clusters with replacement and consume draws group-by-group in canonical order. Do not use NumPy choice or another distribution sampler. For every outer PCG64DXSM stream, record canonical seed string, SHA-256 digest, derived integer seed, raw uint64 first/last words, raw-word count and SHA-256 of all raw uint64 words serialized as 8-byte unsigned big-endian. For every inner Python bootstrap stream, do not call values raw words: record canonical seed string, digest, derived 128-bit seed, exact Python implementation/patch version, algorithm ID python-mt19937-random53-randbelow-v1, total rng.random() calls including rejected candidates, first/last u53 values where u53=floor(rng.random()*2^53) as decimal integers and 14-digit hexadecimal values, rejected randbelow count, accepted cluster-index draw count, and SHA-256 of every consumed u53 integer serialized as 8-byte unsigned big-endian. Also record signature-group/cluster draw order, requested n per randbelow call, scenario/outer-replication IDs, inner replicate count, code commit and configuration/input hash. This makes a replication independently reproducible and safely parallelizable.

**E. Coverage decision and reporting**

For each scenario, estimate coverage of the nominal two-sided 95% percentile interval against the known generator-level target parameter. Report coverage numerator/denominator, empirical coverage, the two-sided 95% Wilson score interval, Monte Carlo standard error, bias, mean interval width, achieved ICC, achieved arm correlation, calibration residuals, cluster-size summary, scenario ID, seeds, versions, runtime, commit and output hashes.

A scenario passes only if (a) empirical coverage is within [0.93, 0.97] inclusive and (b) the entire two-sided 95% Wilson interval lies inside [0.93, 0.97]. If either condition fails or the Wilson interval touches/crosses either tolerance boundary, extend only that scenario to 50,000 outer datasets using the same canonical seed rule and the next replication indices. Apply the same rule once at 50,000. If it still fails or is inconclusive, mark the scenario not validated and retain the corresponding cluster-count/dependence/design restriction. Never average scenarios to hide a failure. Report MCSE; at p=0.95 and 10,000 outer replications it is approximately 0.218 percentage points. Bias and mean width are mandatory diagnostics and cannot override a coverage failure.

A clean-environment rerun must reproduce the per-replication outputs and aggregate hashes from the recorded commit and configuration. Every scenario ID must receive a terminal status of pass, not validated or not estimable; a calibration failure is recorded as not estimable and never silently omitted. Any change to the generator, scenario table, seed derivation, RNG, quadrature, bootstrap method or decision rule creates a new simulation-plan version and requires a full rerun. No simulation study has yet been run; this section defines the future validation requirement only.

### 3.2 Replications and interval

The production bootstrap RNG is python-mt19937-random53-randbelow-v1 as specified above and in the implementation checklist. The simulation's outer DGP uses PCG64DXSM; its inner bootstrap deliberately uses the production Python MT19937 contract. These are separate, domain-separated streams and must not be conflated.

Initial confirmatory default for a **single production benchmark report** (not the nested coverage simulation in §3.1):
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


### 3.6 PCG64DXSM and Box-Muller golden-vector fixture

The outer-stream PCG64DXSM/Box-Muller oracle is tests/fixtures/val008-bootstrap/pcg64dxsm-boxmuller-golden-vectors.json. It contains canonical seed inputs and SHA-256-derived seed integers for S09 and S23, exact random_raw uint64 words, exact u52 mantissas, converted uniform values, Box-Muller cosine normals, and raw-word cursor positions including the binary V_cq0/V_cq1 draws. The fixture was captured with Python 3.13.5 and NumPy 2.3.5; the required simulation environment is Python 3.12.10 and NumPy 2.2.6. NumPy documents a fixed-seed random-integer-stream compatibility guarantee for PCG64DXSM (https://numpy.org/doc/2.2/reference/random/bit_generators/pcg64dxsm.html). CI-49 must verify exact raw words and u52 integers, plus the stated floating-point outputs within fixture tolerance, in the pinned target environment. Do not rewrite fixture expectations to accommodate a mismatch; investigate and version the RNG contract if the pinned target diverges.
