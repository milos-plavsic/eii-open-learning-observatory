"""Immutable types and constants for exploratory retrieval bootstrap statistics."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass

RNG_ALGORITHM = "python-mt19937-random53-randbelow-v1"
QUANTILE_METHOD = "type-7"
MIN_CONFIRMATORY_REPLICATES = 10_000
_UNSTRATIFIED = "__unstratified__"
Signature = tuple[str, ...]


@dataclass(frozen=True, slots=True)
class BootstrapConfig:
    """Immutable paired-bootstrap configuration."""

    confidence_level: float
    replicates: int
    seed: int
    exploratory: bool = False

    def __post_init__(self) -> None:
        if (
            isinstance(self.confidence_level, bool)
            or not isinstance(self.confidence_level, (int, float))
            or not math.isfinite(self.confidence_level)
            or not 0 < self.confidence_level < 1
        ):
            raise ValueError("confidence_level must be finite and strictly between zero and one")
        if not isinstance(self.replicates, int) or isinstance(self.replicates, bool):
            raise ValueError("replicates must be an integer")
        if self.replicates < 2:
            raise ValueError("replicates must be at least two")
        if not isinstance(self.seed, int) or isinstance(self.seed, bool) or self.seed < 0:
            raise ValueError("an explicit non-negative integer seed is required")
        if not isinstance(self.exploratory, bool):
            raise ValueError("exploratory must be a boolean")
        if self.replicates < MIN_CONFIRMATORY_REPLICATES and not self.exploratory:
            raise ValueError(
                f"confirmatory settings require at least {MIN_CONFIRMATORY_REPLICATES} replicates"
            )


@dataclass(frozen=True, slots=True)
class ConfidenceInterval:
    estimate: float
    lower: float
    upper: float


@dataclass(frozen=True, slots=True)
class BootstrapMetricResult:
    metric: str
    control: ConfidenceInterval
    treatment: ConfidenceInterval
    paired_difference: ConfidenceInterval


@dataclass(frozen=True, slots=True)
class BootstrapGroupSummary:
    membership_signature: Signature
    cluster_count: int
    adequacy_tier: str


@dataclass(frozen=True, slots=True)
class BootstrapReport:
    input_hash: str
    confidence_level: float
    replicates: int
    seed: int
    rng_algorithm: str
    quantile_method: str
    query_count: int
    independent_cluster_count: int
    stratum_weights: tuple[tuple[str, float], ...]
    signature_group_shares: tuple[tuple[Signature, str, float], ...]
    groups: tuple[BootstrapGroupSummary, ...]
    metrics: tuple[BootstrapMetricResult, ...]
    confirmatory_eligible: bool
    confirmatory_blockers: tuple[str, ...]
    warnings: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class _Query:
    query_id: str
    cluster_id: str | None
    stratum: str
    control: Mapping[str, float]
    treatment: Mapping[str, float]
    query_hash: str
    query_language: str | None
    target_language: str
    activity_id: str | None
    relevant_block_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class _Cluster:
    key: str
    queries: tuple[_Query, ...]
