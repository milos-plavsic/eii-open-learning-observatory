# VAL-008 bootstrap fixtures

All values in this directory are synthetic and exist only as implementation test oracles. They are not course material, relevance judgments or empirical benchmark results.

- paired-microfixture.json provides an exhaustively enumerable paired-bootstrap distribution and exact type-7 percentile values.
- clustered-stratified-microfixture.json describes cluster preservation, duplicate cluster draws, fixed stratum weights and a non-estimable single-cluster stratum.
- judgment-coverage-microfixture.json distinguishes judged-negative from unjudged blocks and labels pooled recall as qrels-relative.
- cross-stratum-cluster-microfixture.json ensures translated query families are resampled as whole clusters across language strata.
- rng-rejection-boundary-vectors.json fixes the strict randbelow acceptance boundary.
- dgp-shared-cluster-intercept-vectors.json fixes the generator-level shared cluster intercept, query innovation order, paired-arm transforms and binary draw decisions using injected deterministic variates.
- pcg64dxsm-boxmuller-golden-vectors.json fixes SHA-256-derived outer seeds, PCG64DXSM raw uint64 streams, u52 open-interval conversion, Box-Muller normals and binary uniform cursor placement for S09/S23.

These fixtures do not mean bootstrap code or acceptance tests have been implemented. The required tests are specified in docs/val-008/acceptance-test-plan.md.
