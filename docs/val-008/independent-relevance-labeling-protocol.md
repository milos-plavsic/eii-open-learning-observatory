# VAL-008 independent relevance-labeling protocol

Status: assessor protocol. No assessors have been recruited, no production labels have been adjudicated and no relevance corpus has been frozen by the existence of this document.

## 1. Purpose and independence

Produce defensible binary relevance judgments for the VAL-008 v1.0 multilingual educational retrieval benchmark.

EII retains ownership of:
- the relevance definition and protocol;
- the query/document pool and frozen qrels;
- assessor selection and adjudication governance;
- analysis and public conclusions.

Do not make an external product, vendor pilot or model-generated labels a dependency. Machine assistance may help organize candidate pools or flag possible duplicates, but it must not determine authoritative v1.0 relevance labels.

Assessors must be independent of the retriever implementation and must disclose any role in authoring the system, glossary or benchmark queries. Conflicts are recorded and managed before assignment.

## 2. Judgment unit and binary v1.0 rubric

The judgment unit is one frozen query-document/block pair within one course release.

Use binary relevance for v1.0:

- **Relevant (1):** the block provides substantive, accurate evidence that directly answers the query or materially supports the intended educational information need.
- **Not relevant (0):** the block does not materially support the information need, is merely lexically related, is too vague to be useful, or is materially misleading for the query.

Do not award relevance merely because a block shares terminology with the query. Judge the content in the context of the stated course and educational level.

Record a separate non-scoring flag for potentially contradictory, inaccurate or unsafe content when needed. Do not collapse content safety/accuracy into relevance; those require separate assessment dimensions.

If the query requires multiple blocks, each block is judged for its own contribution. Record any multi-block evidence requirement in the query metadata; do not infer that one block must answer an inherently multi-part question by itself.

The binary rubric and its examples must be approved before production labeling. Graded relevance is deferred until a later assessor study validates a separate ordinal rubric.

## 3. Assessors and competence

Each query-document pair must receive two independent judgments before adjudication.

For every assessor, record:
- pseudonymous assessor_id;
- language competence for the query and document languages;
- subject-matter competence;
- relevant educational expertise;
- training/calibration completion;
- declared conflicts and mitigation;
- protocol version.

Each of the two assessors must individually be competent to judge the query and document in the relevant language(s), including cross-language relationships. If no two suitably competent assessors are available, mark the pair out of scope or recruit qualified language support; do not let one assessor rely on a machine translation that the other assessor did not use. Machine translation may be supplied as a consistent aid only if the protocol records it and both assessors can independently verify the source-language meaning.

Use a third adjudicator for disagreements. The adjudicator should have appropriate subject/language competence and should not be the developer of the system being evaluated.

## 4. Blinding and task presentation

To reduce bias:
- hide retriever/system names, control/treatment assignment, ranking position, scores, query-plan traces and glossary-expansion state;
- randomize candidate-document order for each assessor;
- give assessors the query, target course context and block content with stable opaque IDs;
- provide no indication whether a document came from the baseline, glossary treatment or random audit sample;
- do not let assessors see each other's judgments before submitting their own.

Assessors may see the course learning outcome or necessary context if it is part of the information need, but that context must be identical for both assessors.

Preserve task assignment and randomization seeds to reconstruct the assessment process.

## 5. Training and calibration

Run a separate calibration exercise before production labeling:
1. Explain the binary rubric and examples, including lexical overlap without substantive support, direct evidence, supporting evidence and misleading material.
2. Have all assessors judge the same calibration items independently.
3. Compare disagreement patterns and discuss rubric ambiguities.
4. Revise the protocol before production if needed.
5. Re-run calibration on a held-out calibration subset after training.

Calibration items must not enter the final qrels unless they are re-assessed under the final rubric and protocol version. Record rubric version and training decisions.

## 6. Production labeling

- Assign each pair to two assessors independently.
- Do not reveal the first judgment to the second assessor.
- Preserve original judgments as immutable records.
- Require a reason code for uncertain or borderline cases; free-text rationales may be retained where permitted.
- Track missing, abstained and out-of-scope judgments separately from relevance 0.
- Reassign language/subject mismatches before adjudication.
- Keep assignment completion, timestamps and protocol versions in the audit log.

A missing judgment is never converted to non-relevant. Production qrels are not complete until every candidate document needed for the declared evaluation depth is judged or explicitly excluded under a reviewed rule.

## 7. Agreement and adjudication

Before adjudication, calculate agreement from the two original independent binary judgments, before any adjudicated labels are substituted. Let:
- **a** = number of pairs both assessors label relevant (1,1);
- **d** = number of pairs both assessors label not relevant (0,0);
- **b** = number of pairs assessor A labels relevant and assessor B labels not relevant (1,0);
- **c** = number of pairs assessor A labels not relevant and assessor B labels relevant (0,1);
- **N** = a + b + c + d, the number of pairs with two complete, comparable judgments.

Use and report these exact conventions:
- **Raw percentage agreement:** (a + d) / N.
- **Positive-specific agreement:** 2a / (2a + b + c).
- **Negative-specific agreement:** 2d / (2d + b + c).
- **Cohen's kappa:** (P_o - P_e) / (1 - P_e), where P_o = (a + d) / N and P_e = (pA+ × pB+) + (pA- × pB-); pA+ and pB+ are each assessor's observed positive proportions, and pA- and pB- are their observed negative proportions.

Report the four cell counts, N, each assessor's positive-label prevalence, and all four statistics. If N is zero, or a class-specific agreement denominator is zero, report that statistic as **not estimable (NA)** with the reason; do not silently substitute zero. If P_e = 1, Cohen's kappa is not estimable and must be reported as NA. Do not calculate agreement on adjudicated labels.

For confidence intervals or uncertainty estimates, state the method and resampling unit. If query-document pairs are clustered within queries, resample queries (or the appropriate higher-level independent unit), not individual pairs as though they were independent. Report overall results and the prespecified language/subject strata; suppress or flag strata too small for meaningful interpretation.

Before adjudication, report:
- raw percentage agreement;
- Cohen's kappa for two complete binary raters;
- positive agreement and negative agreement separately;
- confusion matrix and prevalence of positive labels;
- language, subject and query-type stratified agreement;
- confidence intervals or uncertainty estimates for agreement statistics where sample size supports them.

Kappa is sensitive to prevalence and marginal distributions. Do not interpret it alone or treat a single threshold as proof of label quality. Report positive/negative agreement and label prevalence alongside it. If missing ratings or more than two raters are present, select a suitable coefficient such as Krippendorff's alpha and explain its assumptions.

Use a provisional operational target of Cohen's kappa around 0.70 as a review trigger, not a universal pass/fail law. Low agreement, strong language-specific differences or low positive agreement require rubric review and assessor retraining before production labels are frozen.

Every disagreement is adjudicated by the third reviewer. Preserve both original judgments, the adjudicated binary label, adjudicator identity, reason code and rationale, rubric/protocol version, timestamp and qrels revision.

Do not overwrite disagreement with the adjudicated label. The original labels are required to calculate agreement and audit label reliability.

## 8. Label quality assurance

- Insert hidden repeat items to measure within-assessor consistency.
- Audit a random sample of agreement cases as well as all disagreements.
- Audit low-frequency languages and rare query strata deliberately.
- Re-review any systematic assessor drift after rubric changes or long gaps.
- Investigate inconsistent label rates across language/subject groups.
- Freeze the production qrels only after a quality review of the label and adjudication logs.

AI-generated relevance judgments may be used only as a non-authoritative triage signal. They must not replace human judgments or adjudication, and any use must be declared.

## 9. Qrels versioning and provenance

Each frozen qrel should contain:
- benchmark_id and manifest version;
- course_release_id and content hash;
- query_id and query hash;
- document/block ID and content hash;
- two original assessor labels;
- adjudicated label and adjudication metadata if disagreement occurred;
- rubric version;
- language and subject stratum;
- judgment status (judged, abstained, missing, excluded);
- provenance and timestamps.

Store assessor identities as pseudonymous IDs in public artifacts. Keep any re-identification key separate under restricted access. Publish detailed personal information about assessors only with their informed consent.

Any label correction creates a new qrels version and hash. Never rewrite a frozen qrels file in place.

## 10. Completion gate

Independent labeling is complete only after:
- assessor qualifications and conflicts are documented;
- calibration and rubric version are approved;
- every required pair has two independent judgments or a documented exception;
- agreement is reported before adjudication;
- all disagreements are adjudicated with audit records;
- the final qrels hash and provenance are frozen;
- an independent reviewer inspects the process and sample records.

No production labels, agreement results or assessor sign-off are claimed by this protocol document.
