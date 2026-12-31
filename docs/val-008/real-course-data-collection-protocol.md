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

For each query record:
- stable query_id;
- source course/release;
- query language and target content language;
- subject and query-type stratum;
- cluster_id for shared learning objective, lesson, source authoring template or paraphrase family;
- query origin and author role;
- intended information need;
- any translation/adaptation provenance;
- whether the query was used for development, calibration or final evaluation.

Keep development and calibration queries separate from final evaluation queries. Once a query is included in the final benchmark, it must not be used to repeatedly tune the retriever or glossary. Any contamination must be disclosed and may require replacing the affected query before freeze.

Translation is not evidence of independent information needs. Related translations, paraphrases and variants should share a cluster where appropriate.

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

For the pilot, inspect query counts, cluster-size distribution and coverage by course, language, subject and query type. Use the pilot to estimate workload and interval precision; do not use its results as confirmatory evidence if it influenced benchmark design or system tuning.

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
