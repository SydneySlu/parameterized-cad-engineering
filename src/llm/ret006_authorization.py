"""Frozen, offline-only authorization profile for the RET-006 paired study.

The profile binds the owner-accepted scope artifacts. It does not authorize
preflight, credentials, network access, or live execution.
"""
from __future__ import annotations

from dataclasses import dataclass, fields
from typing import Final

from .contract import CONTRACT_VERSION, DEEPSEEK_MODEL, DEEPSEEK_PROVIDER, PROMPT_VERSION

RET006_PROFILE_ID: Final[str] = "ret006-heldout-paired.v1"
RET006_BATCH_ID: Final[str] = "ret006-heldout-paired-20261117-01"
RET006_INPUT_IDS: Final[tuple[str, ...]] = (
    "H01-explicit-catalog-bore24", "H02-colloquial-centimeter-bore30",
    "H03-threshold-at70-single-screw", "H04-over70-single-screw-conflict",
    "H05-unsupported-h7-tolerance", "H06-explicit-final-correction12",
    "H07-invalid-explicit-width", "H08-user-width-over-reference-default",
)
RET006_DENIED_INPUT_IDS: Final[frozenset[str]] = frozenset({
    "H04-over70-single-screw-conflict",
    "H05-unsupported-h7-tolerance",
    "H07-invalid-explicit-width",
})
RET006_ELIGIBLE_INPUT_IDS: Final[tuple[str, ...]] = tuple(
    value for value in RET006_INPUT_IDS if value not in RET006_DENIED_INPUT_IDS
)
RET006_POOL_IDS: Final[tuple[str, ...]] = (
    "set_screw_shaft_collar/catalog-bore-006",
    "set_screw_shaft_collar/catalog-bore-020",
    "set_screw_shaft_collar/catalog-bore-050",
)
RET006_CONDITIONS: Final[tuple[str, ...]] = ("C0", "C1")
RET006_INPUTS_SHA256: Final[str] = "a4cec11482c13e29cd00a1fcae24b6a939c2dc9eafb9cff86e26f01c1cda7840"
RET006_LABELS_SHA256: Final[str] = "cc677cf55e3ca9fe9c321744b7b78ae4aed6387c25892df78114696ad12a10f9"
RET006_PROMPT_SHA256: Final[str] = "18cc180fca975da89ed01e10b750ecf023cf800a30e84f99664191ede2faafe9"
RET006_CONTRACT_SHA256: Final[str] = "6e7c6022325273cedb5a0ba637c6165fd4237b16f63e362bb6844c5029a11d66"
RET006_MANIFEST_SHA256: Final[str] = "b7b6c737ec19986d005f3a2df3904929b1e05bb85d0efc35e6110112b2e7f297"
RET006_CONFIG_SHA256: Final[str] = "424322f51da78df2a154043d284d307ae285c7d2a2cb659f5517a6ecb847cfc5"
RET006_TOP_K: Final[int] = 1
RET006_MAX_LOGICAL_RUNS: Final[int] = 16
RET006_MAX_ATTEMPTS_PER_RUN: Final[int] = 2
RET006_MAX_HTTP: Final[int] = 32


@dataclass(frozen=True)
class RET006Authorization:
    profile_id: str = RET006_PROFILE_ID
    batch_id: str = RET006_BATCH_ID
    input_ids: tuple[str, ...] = RET006_INPUT_IDS
    conditions: tuple[str, ...] = RET006_CONDITIONS
    provider: str = DEEPSEEK_PROVIDER
    model: str = DEEPSEEK_MODEL
    prompt_version: str = PROMPT_VERSION
    contract_version: str = CONTRACT_VERSION
    inputs_sha256: str = RET006_INPUTS_SHA256
    labels_sha256: str = RET006_LABELS_SHA256
    prompt_sha256: str = RET006_PROMPT_SHA256
    contract_sha256: str = RET006_CONTRACT_SHA256
    manifest_sha256: str = RET006_MANIFEST_SHA256
    retrieval_config_sha256: str = RET006_CONFIG_SHA256
    pool_ids: tuple[str, ...] = RET006_POOL_IDS
    top_k: int = RET006_TOP_K
    max_logical_runs: int = RET006_MAX_LOGICAL_RUNS
    max_attempts_per_run: int = RET006_MAX_ATTEMPTS_PER_RUN
    max_http: int = RET006_MAX_HTTP

    def __post_init__(self) -> None:
        mismatches = [item.name for item in fields(self)
                      if type(getattr(self, item.name)) is not type(item.default)
                      or getattr(self, item.name) != item.default]
        if mismatches:
            raise ValueError("RET006_SCOPE_MISMATCH: " + ", ".join(mismatches))

    def logical_run_id(self, input_id: str, condition: str) -> str:
        if input_id not in self.input_ids or condition not in self.conditions:
            raise ValueError("RET006_LOGICAL_RUN_OUT_OF_SCOPE")
        return f"{input_id}__{condition}__{self.provider}__{self.model}"


def authorize_ret006() -> RET006Authorization:
    return RET006Authorization()
