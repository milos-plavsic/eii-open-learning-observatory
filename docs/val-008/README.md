# VAL-008 research and validation programme

Status: planning and protocol specification. No real-course corpus has been frozen, no independent relevance-label campaign has been completed, and VAL-008 remains open.

Parent tracking issue: [VAL-008: Human-labeled multilingual retrieval benchmark](https://github.com/milos-plavsic/eii-open-learning-observatory/issues/7).

## Adopted decisions

1. Implement paired bootstrap confidence intervals first. Use the benchmark's paired per-query evidence, and make cluster-aware and stratified resampling explicit.
2. Start real-course collection and independent relevance labeling in parallel with the statistical engineering work. Neither workstream depends on completion of the bootstrap implementation.
3. Keep binary relevance for VAL-008 v1.0. Graded relevance and graded nDCG are a separately versioned extension after the assessor rubric has been validated.
4. Do not make Memora Checks or another vendor tool a dependency. EII owns the corpus, labels, protocol, analysis and conclusions.
5. Do not close VAL-008 because code or synthetic tests pass. Closure requires the empirical evidence listed in the parent issue and the gates in these documents.

## Workstreams

| Workstream | Primary output | Can proceed while |
|---|---|---|
| A. Statistical engineering | Paired bootstrap API, inference report, deterministic tests | B and C curate data and labels |
| B. Real-course collection | Rights-cleared course snapshots, multilingual query set, candidate-document pools | A implements statistics and C develops rubric |
| C. Independent labeling | Blinded double judgments, agreement report, adjudication log, binary qrels | A implements statistics and B acquires material |
| D. Integration and freeze | Versioned manifest, frozen qrels, reproducible benchmark report | A, B and C pass their gates |

The workstreams share stable identifiers and a common manifest contract, but no workstream may silently change another workstream's frozen inputs.

## Documents

- [Phase 3 statistical evaluation specification](phase-3-statistical-spec.md)
- [Phase 3 implementation checklist](phase-3-implementation-checklist.md)
- [Acceptance test plan](acceptance-test-plan.md)
- [Real-course data collection protocol](real-course-data-collection-protocol.md)
- [Independent relevance-labeling protocol](independent-relevance-labeling-protocol.md)

The protocols explicitly define the query-weighted primary estimand and variant controls, simulation-backed cluster-adequacy restrictions, binary positive/negative agreement calculations, and the operational data-governance gate required before course ingestion or assessor access.

## Current baseline

The merged native benchmark API records stable query identity, binary relevant block IDs, per-query Recall@k, Precision@k, hit rate, MRR and binary nDCG, rankings, hashes, retriever configuration and glossary provenance. Paired comparison validates matching query sets, query hashes, judgments, course release, cutoffs, depth and metadata. The existing case model already carries optional stratum and cluster identifiers.

The API does not yet calculate confidence intervals, perform resampling, validate a frozen benchmark manifest, manage human judgments or establish real-course retrieval quality. These remain future work. Passing the current synthetic suite is not evidence of empirical validity.

## Definition of done for this planning package

This package is ready for technical review when:
- the statistical estimand and resampling units are explicit;
- bootstrap assumptions, limits and failure conditions are documented;
- implementation tasks map to measurable acceptance tests;
- data and assessor workstreams can start without waiting for statistical code;
- governance, privacy, rights and incomplete-judgment risks are addressed;
- no real-world data, human labels, independent review or VAL-008 closure is represented as complete.

Implementation and empirical completion are tracked separately from this planning package.
