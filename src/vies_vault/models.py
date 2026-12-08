"""Data models for VIES consultation receipts, fuzzy matching, and WORM audit vault."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class VatCheckResult:
    """Result of validating an EU VAT number format."""

    valid: bool
    country_code: str
    vat_number: str
    normalized: str
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ViesReceipt:
    """VIES consultation receipt record."""

    request_identifier: str
    requester_vat: str
    target_vat: str
    valid_status: bool
    consultation_date: str
    trader_name: str
    trader_address: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ViesVerificationResult:
    """Result of verifying a VIES consultation receipt for zero-rating."""

    valid: bool
    cross_border: bool
    requester_country: str
    target_country: str
    receipt_digest: str
    errors: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "cross_border": self.cross_border,
            "requester_country": self.requester_country,
            "target_country": self.target_country,
            "receipt_digest": self.receipt_digest,
            "errors": list(self.errors),
        }


@dataclass(frozen=True, slots=True)
class TraderMatchResult:
    """Result of fuzzy trader name and address matching."""

    matched: bool
    name_score: float
    address_score: float
    combined_score: float
    min_score: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class WormEntry:
    """Single hash-chained WORM audit vault entry."""

    seq: int
    timestamp: str
    prev_hash: str
    entry_hash: str
    payload: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class WormVerificationResult:
    """Result of verifying a WORM audit vault ledger."""

    valid: bool
    entry_count: int
    head_hash: str
    errors: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "entry_count": self.entry_count,
            "head_hash": self.head_hash,
            "errors": list(self.errors),
        }
