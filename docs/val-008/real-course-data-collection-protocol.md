# VAL-008 real-course data collection protocol

Status: collection protocol. No course is accepted, collected or frozen by the existence of this document.

## 1. Purpose

Create a reusable multilingual educational retrieval test collection that represents authentic course content and meaningful information needs. The collection must support binary relevance judgments, paired glossary-expansion evaluation and language-stratified analysis.

This workstream begins in parallel with statistical engineering. It does not depend on bootstrap code being complete.

## 2. Governance and permitted sources

Before collecting a course release, record:
- rights holder and source of the material;
- licence or written permission covering research evaluation and intended publication;
- course owner/contact and date of permission;
- permitted storage, transformation, redistribution and citation;
- restrictions on derivative datasets and public qrels.

Exclude by default:
- student names, IDs, grades, submissions, messages, support requests or activity traces;
- private teacher notes, staff communications and restricted resources;
- personal data or confidential material;
- material whose research or publication rights are unclear.

Use educational course material only. Do not infer permission to redistribute from mere public accessibility. If the corpus cannot be redistributed, document the restriction and design a reproducible, rights-compliant evaluation package that does not expose the underlying content.

Maintain a source register. A course cannot enter the frozen set until rights and privacy review are recorded.

### 2.1 Operational data-governance controls

Rights clearance alone is not a complete data-governance approval. Before any course material is downloaded into EII-controlled storage, transformed, labeled or shared with an assessor, create a course-level data-governance record and obtain documented approval from the designated EII data owner and a competent privacy/legal reviewer where required by the applicable law and institutional arrangements.

The record must cover:

1. **Roles and purpose:** identify the data owner, collection lead, authorized processors/assessors, source rights holder, precise research purpose and permitted secondary uses. Determine and document the applicable controller/processor roles rather than assuming that a licence resolves personal-data obligations.
2. **Lawful authority and rights:** retain the licence or written permission, permitted research/publication uses, attribution requirements, redistribution restrictions, territorial/time limits and any required data-processing or confidentiality agreements. Record the applicable lawful basis for any personal data that cannot be excluded, or exclude the material if that basis is not established. Do not treat public availability as consent or lawful authority.
3. **Privacy screening and minimization:** inspect source material before ingestion for direct identifiers, indirect identifiers, learner records, grades, submissions, private communications, sensitive disclosures and embedded metadata. Exclude such material by default. If an exceptional inclusion is proposed, require documented necessity, lawful basis, minimization, risk assessment and approval before processing. Conduct and record a DPIA or equivalent screening where applicable.
4. **Storage and access:** name the approved storage location and hosting jurisdiction; restrict access by least privilege and named roles; use encryption in transit and at rest where supported; protect credentials separately; enable access logging; and prohibit public links or personal-device copies unless explicitly approved. Assess cross-border access and transfers before granting access to assessors or collaborators.
5. **Assessor and partner controls:** provide only the minimum pseudonymized content required for the task. Require confidentiality and handling instructions, prohibit onward sharing and unapproved local retention, and record each recipient, access period and permitted purpose. A vendor or external service must not receive corpus content without separate written approval, contractual safeguards and a documented necessity assessment. No vendor is a default dependency.
6. **Retention, deletion and backups:** define retention periods for source snapshots, working copies, derived text, query pools, assessor exports, audit logs and backups before collection. Specify deletion triggers, responsible owner, deletion-verification method and backup expiry. Retain only the minimum provenance needed to demonstrate rights and reproducibility after content deletion.
7. **Incidents and requests:** document the contact and escalation path for suspected disclosure, unauthorized access, rights-holder complaints, correction/takedown requests and data-subject requests where applicable. Define containment, access suspension, evidence preservation, notification assessment and removal from active datasets.
8. **Release review:** classify each artifact as private, controlled-access or public. Review course text, query text, labels, rationales, filenames, metadata and logs for personal/confidential information and licence restrictions before publication. Publish hashes or manifests instead of source text when redistribution is not permitted.

The governance record must include approval dates, reviewer identities/roles, unresolved restrictions, retention/deletion dates, storage/access decisions and the exact course-release hash to which approval applies. A material change in source, purpose, recipients, hosting location or publication plan requires renewed review.

**Collection gate:** no material may be ingested or assigned to assessors until rights clearance, privacy screening, storage/access approval and retention/deletion rules are complete. If any required approval is missing or uncertain, quarantine the candidate source and do not use it for VAL-008.

## 3. Course sampling frame

Select courses purposively to cover the intended use cases, while reporting that the sample is not automatically representative of all education.

Record at minimum:
- subject/domain;
- educational level;
- source platform/format;
- course release ID and immutable content hash;
- target language(s);
- document/block counts;
- licence/permission reference;
- inclusion/exclusion rationale;
- snapshot and preprocessing version.

Aim for more than one subject and more than one language. Include Serbian and English where rights-cleared source material is available, and add further languages based on real course availability and qualified assessors rather than translation convenience alone.

Freeze each course snapshot before final query generation and relevance assessment. A course update creates a new release identity and requires a new manifest version.

## 4. Query generation and leakage control

Queries should represent educational information needs rather than copy text fragments from the target block.

Use a documented mixture of:
- direct factual questions;
- paraphrased information needs;
- conceptual/explanatory questions;
- prerequisite or relationship questions;
- terminology and glossary-variation questions;
- cross-language queries;
- questions requiring evidence across more than one block.

Queries may be authored by qualified educators and subject experts. Authentic educator or learner queries may be included only with appropriate consent, de-identification and governance review. Do not use student records or private learner traces for v1.0.

Before authoring final benchmark queries, construct an **eligible information-need-cluster frame** for each selected course. A frame unit is the underlying learning information need, not a language rendering or a paraphrase. Assess source rights, availability and eligibility for every unit using the same frame-wide rule, same outreach/contact method and same response window before selecting any clusters. For each eligible need, freeze a `planned_signature` as the canonical sorted set of query strata its planned variants will occupy; record it in the frame manifest before SRSWOR. The planned query set must be authorable under the documented query-elicitation rules before the cluster is eligible for selection. Record the frame definition, frame size by signature group, inclusion/exclusion rules and source of candidate needs. For the confirmatory Phase 3 v1 uniform-bootstrap branch, select cluster IDs by simple random sampling without replacement independently within each predeclared, mutually exclusive membership-signature group. If group g contains N_g eligible clusters and n_g are selected, every cluster in that group must have the same first-order inclusion probability pi_g=n_g/N_g; different groups may have different pi_g. Use a reproducible preregistered random selection procedure before writing query variants; record the immutable frame hash, N_g, planned/realized n_g, random order or audit trace, RNG/seed, common within-group pi_g, selected IDs and disposition of every frame unit. The interval conditions on fixed signature-group query-mass shares λ_{g|h} and fixed stratum weights W_h; it does not estimate the eligible frame's natural signature-group mixture when group sampling fractions/query masses differ. No PPS or unequal first-order inclusion probabilities within a signature group, adaptive selection or undocumented replacement design is accepted for the confirmatory uniform bootstrap. Different common pi_g values between groups are permitted because the inferential target conditions on the frozen lambda_{g|h} query-mass shares. This does not make the percentile bootstrap a design-based confidence interval for the finite frame. If the finite eligible frame itself is the target, either evaluate it as a census or specify a separate survey-design variance method with the appropriate finite-population treatment.

For each selected information-need cluster, generate one or more query observations. Record:
- stable query_id;
- source course/release;
- query language and target content language;
- subject and query-type stratum;
- cluster_id for the shared underlying information need;
- query origin and author role;
- intended information need;
- any translation/adaptation provenance;
- selection frame ID/hash, signature group, SRSWOR method, N_g, n_g, common pi_g=n_g/N_g and auditable random selection trace;
- whether the query was used for development, calibration or final evaluation.

The same cluster_id must be retained across translations, paraphrases and query types that express the same underlying information need, even when those observations belong to different strata. Do not split a cluster merely to fit a stratum. The statistical procedure groups clusters by their stratum-membership signature and resamples each complete cluster as a unit. After the query variants are authored, but before qrels, assessor labels, system outputs or metric outcomes are inspected, compute the `realized_signature` as the canonical sorted set of distinct strata actually represented by the cluster's query records. Require exact equality with the frozen `planned_signature`; missing or extra strata fail the confirmatory gate. Do not reassign a sampled cluster to another signature group or split it. Query authoring may be completed/corrected to the already frozen plan before outcome inspection; if exact realization remains impossible, the confirmatory sample is ineligible. Any planned-signature redesign requires a full-frame restart and fresh SRSWOR, not a selected-cluster substitution. Record both values and the pre-outcome validation result. The query-weighted primary superpopulation result is conditional on fixed signature-group query-mass shares λ_{g|h} within each stratum, frozen from the original sample by default. These group-mixture shares and the separate fixed stratum weights are recorded before bootstrap execution; neither is recalculated in bootstrap replicates. Do not describe this result as estimating the eligible frame's natural group mixture unless independently sourced target query-mass weights were preregistered.

Keep development and calibration clusters separate from final evaluation clusters. Once a cluster is included in the final benchmark, its queries must not be used to repeatedly tune the retriever or glossary. Any contamination must be disclosed. Do not replace a selected cluster one-for-one after the draw; if the selection frame must change, apply a uniform frame-wide eligibility screen to every original frame unit, freeze a new frame hash, discard the entire old sample, and perform a fresh SRSWOR before outcome inspection.

**No one-for-one post-selection replacement.** If a selected cluster is unavailable or refuses after the draw, do not replace it individually or draw a substitute. Retain the disposition and mark the confirmatory SRSWOR sample ineligible unless the original selected cluster is recovered. A restart is allowed only after the same documented availability/eligibility criteria, outreach/contact method and response window have been applied to every unit in the entire frame, selected and nonselected alike, before any benchmark outcomes, qrels, labels or system results are inspected; freeze a new frame ID/hash, discard the entire old sample/draw, use a fresh seed and perform a complete new SRSWOR from scratch. A selected-unit-specific refusal cannot justify a one-for-one replacement. If clusters are selected purposively/conveniently, record that fact and use only the explicitly separate model-based stability branch when exchangeability is defensible; it is not design-based evidence that the selected queries represent a wider population. If clusters have unequal first-order inclusion probabilities within a signature group (for example within-group PPS), or if nonresponse/replacement makes within-group probabilities unequal or unknown, do not use the current confirmatory uniform cluster bootstrap. Different common pi_g values between groups are allowed under the conditional-mixture target. Fail closed pending a separate weighted/survey-design method and validation. If the eligible frame cannot be enumerated and no defensible exchangeability assumption exists, report descriptive finite-benchmark point estimates without an inferential interval.

## 5. Candidate-document pool construction

The purpose of the pool is to give all evaluated systems a fair opportunity to contribute candidate relevant material.

Before labeling, specify:
- retriever/system configurations contributing to the pool;
- fixed ranking depth for every system;
- document identity and duplicate-resolution rules;
- pool version and generation code;
- audit sample selection and seed.

Recommended pilot:
1. Generate rankings for a predeclared baseline without glossary expansion.
2. Generate rankings for the matched glossary-expansion treatment.
3. Add at least one materially different retrieval baseline where feasible, to reduce pool bias.
4. Pool the union of candidate documents through a fixed depth, initially consider top 20 per system/query.
5. Add a documented random sample of documents outside the pool for a pool-completeness audit.
6. Deduplicate using stable block IDs and content hashes while retaining source provenance.

Top-20 is a pilot starting point, not a universal optimum. Validate pool depth against the size of each course and the judgment budget before locking the final protocol. For small courses, exhaustive judging per query may be feasible and is preferable where practical.

No evaluated system may contribute an untracked post-freeze pool document. If a future system retrieves an unjudged document, the primary benchmark result must flag/fail the affected query until the document is judged under the controlled qrels extension process. Never silently treat unjudged as irrelevant.

Even when all evaluated top-k documents are judged, a pooled qrels file may omit relevant documents that no pool contributor retrieved. Recall@k must then be called qrels-relative (judged-pool-relative) recall. Do not claim corpus-wide recall unless all course blocks are exhaustively judged for each query or a validated incomplete-judgment estimator is reported separately. The out-of-pool audit is evidence about pool completeness, not proof of completeness.

## 6. Proposed pilot coverage and adequacy

Do not impose a universal query count without a pilot. Determine the final number of queries and clusters from:
- subject/language coverage requirements;
- expected cluster dependence;
- assessor capacity;
- observed variance and confidence-interval width in a separate pilot;
- desired precision for the primary metric difference.

Report the number of queries and independent clusters separately. A large query count derived from only a few learning objectives is not a large independent sample.

For the pilot, inspect query counts, cluster-size distribution, cluster stratum-membership signatures and coverage by course, language, subject and query type. Confirm that each membership-signature group has enough independently selected clusters for the planned cluster bootstrap. Use the pilot to estimate workload and interval precision; do not use its results as confirmatory evidence if it influenced benchmark design or system tuning.

The benchmark's default fixed stratum weights are the observed query shares in the frozen selected-course sample. If the intended estimand requires external target-population weights, the eligible frame must provide defensible population counts/shares and those weights must be preregistered before evaluation. Do not describe sample-share weights as population weights.

## 7. Immutable collection manifest

Before freeze, assemble a manifest that records:
- manifest ID/version and creation time;
- code and preprocessing revision;
- course release IDs, content hashes, source rights and licence references;
- query IDs, query hashes, language, strata and cluster IDs;
- query inclusion/exclusion and development/final split;
- candidate systems and exact configuration hashes;
- pool depth, pool document IDs/hashes, audit sample and seed;
- qrels version/hash and judgment coverage;
- metric cutoffs, max_depth and primary endpoint;
- bootstrap configuration to be used after inference implementation;
- known limitations and approvals.

Store source text only where permitted. Keep personal data out of the manifest and logs.

## 8. Collection review gate

A collection reviewer must verify:
- permissions and rights cover the exact research and publication use;
- no learner/personal/confidential information is present;
- the intended languages and course domains are represented;
- query clusters and strata are justified before outcome inspection;
- the pool was produced by the predeclared procedure;
- the audit sample is reproducible;
- every evaluated top-k can be judged;
- the development/final split is protected from leakage.

Only after this review may the collection be considered a candidate for benchmark freeze. A collected course is not automatically a validated benchmark.
