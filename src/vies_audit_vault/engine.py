"""Core VIES VAT verifier, fuzzy trader-address matcher, and WORM audit vault."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from .models import (
    TraderMatchResult,
    VatCheckResult,
    ViesReceipt,
    ViesVerificationResult,
    WormEntry,
    WormVerificationResult,
)

EU_VAT_PATTERNS: dict[str, re.Pattern[str]] = {
    "AT": re.compile(r"^U\d{8}$"),
    "BE": re.compile(r"^[01]\d{9}$"),
    "BG": re.compile(r"^\d{9,10}$"),
    "CY": re.compile(r"^\d{8}[A-Z]$"),
    "CZ": re.compile(r"^\d{8,10}$"),
    "DE": re.compile(r"^\d{9}$"),
    "DK": re.compile(r"^\d{8}$"),
    "EE": re.compile(r"^\d{9}$"),
    "EL": re.compile(r"^\d{9}$"),
    "ES": re.compile(r"^[A-Z0-9]\d{7}[A-Z0-9]$"),
    "FI": re.compile(r"^\d{8}$"),
    "FR": re.compile(r"^[A-Z0-9]{2}\d{9}$"),
    "HR": re.compile(r"^\d{11}$"),
    "HU": re.compile(r"^\d{8}$"),
    "IE": re.compile(r"^(\d{7}[A-Z]{1,2}|\d[A-Z+*]\d{5}[A-Z])$"),
    "IT": re.compile(r"^\d{11}$"),
    "LT": re.compile(r"^(\d{9}|\d{12})$"),
    "LU": re.compile(r"^\d{8}$"),
    "LV": re.compile(r"^\d{11}$"),
    "MT": re.compile(r"^\d{8}$"),
    "NL": re.compile(r"^\d{9}B\d{2}$"),
    "PL": re.compile(r"^\d{10}$"),
    "PT": re.compile(r"^\d{9}$"),
    "RO": re.compile(r"^\d{2,10}$"),
    "SE": re.compile(r"^\d{12}$"),
    "SI": re.compile(r"^\d{8}$"),
    "SK": re.compile(r"^\d{10}$"),
    "XI": re.compile(r"^(\d{9}|\d{12}|GD\d{3}|HA\d{3})$"),
}

_LEGAL_SUFFIXES = frozenset(
    {
        "GMBH",
        "AG",
        "KG",
        "OHG",
        "UG",
        "SA",
        "SAS",
        "SARL",
        "SL",
        "SLU",
        "SRL",
        "SPA",
        "BV",
        "NV",
        "AB",
        "OY",
        "AS",
        "APS",
        "LTD",
        "LIMITED",
        "INC",
        "LLC",
        "PLC",
        "SP",
        "ZOO",
    }
)
_REQ_ID_RE = re.compile(r"^[A-Za-z0-9_-]{6,64}$")


def validate_eu_vat(raw: str) -> VatCheckResult:
    """Validate an EU VAT number (27 member states + XI)."""
    norm = re.sub(r"[\s.-]+", "", raw.strip().upper())
    if len(norm) < 4:
        return VatCheckResult(
            valid=False,
            country_code="",
            vat_number="",
            normalized=norm,
            reason="VAT number too short",
        )
    cc = norm[:2]
    body = norm[2:]
    pattern = EU_VAT_PATTERNS.get(cc)
    if pattern is None:
        return VatCheckResult(
            valid=False,
            country_code=cc,
            vat_number=body,
            normalized=norm,
            reason=f"Unsupported EU VAT country prefix {cc!r}",
        )
    if not pattern.match(body):
        return VatCheckResult(
            valid=False,
            country_code=cc,
            vat_number=body,
            normalized=norm,
            reason=f"VAT body {body!r} does not match {cc} format",
        )
    return VatCheckResult(
        valid=True,
        country_code=cc,
        vat_number=body,
        normalized=norm,
        reason="Valid EU VAT format",
    )


def verify_vies_receipt(receipt: ViesReceipt) -> ViesVerificationResult:
    """Verify a VIES consultation receipt for EU cross-border zero-rating."""
    errors: list[str] = []
    req_id = receipt.request_identifier.strip()
    if not _REQ_ID_RE.match(req_id):
        errors.append("INVALID_REQUEST_ID: request_identifier must be 6-64 alphanumeric chars")

    req_vat = validate_eu_vat(receipt.requester_vat)
    if not req_vat.valid:
        errors.append(f"INVALID_REQUESTER_VAT: {req_vat.reason}")

    tgt_vat = validate_eu_vat(receipt.target_vat)
    if not tgt_vat.valid:
        errors.append(f"INVALID_TARGET_VAT: {tgt_vat.reason}")

    cross_border = (
        bool(req_vat.country_code)
        and bool(tgt_vat.country_code)
        and req_vat.country_code != tgt_vat.country_code
    )
    if req_vat.valid and tgt_vat.valid and not cross_border:
        errors.append("NOT_CROSS_BORDER: requester and target VAT share the same member state")

    if not receipt.valid_status:
        errors.append("VIES_STATUS_INVALID: VIES consultation returned valid=False")

    try:
        datetime.fromisoformat(receipt.consultation_date.strip().replace("Z", "+00:00"))
    except ValueError:
        errors.append("INVALID_CONSULTATION_DATE: expected ISO-8601 date/datetime")

    if not receipt.trader_name.strip():
        errors.append("MISSING_TRADER_NAME: trader_name is empty")

    canonical = json.dumps(receipt.to_dict(), sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest().upper()

    return ViesVerificationResult(
        valid=len(errors) == 0,
        cross_border=cross_border,
        requester_country=req_vat.country_code,
        target_country=tgt_vat.country_code,
        receipt_digest=digest,
        errors=tuple(errors),
    )


def _normalize_text(raw: str, strip_legal: bool = False) -> str:
    cleaned = re.sub(r"[^A-Z0-9\s]", " ", raw.upper())
    tokens = [tok for tok in cleaned.split() if tok]
    if strip_legal:
        tokens = [tok for tok in tokens if tok not in _LEGAL_SUFFIXES]
    return " ".join(tokens)


def match_trader_address(
    expected_name: str,
    actual_name: str,
    expected_address: str,
    actual_address: str,
    min_score: float = 0.75,
) -> TraderMatchResult:
    """Compute fuzzy similarity between invoice trader details and VIES response."""
    n1 = _normalize_text(expected_name, strip_legal=True)
    n2 = _normalize_text(actual_name, strip_legal=True)
    a1 = _normalize_text(expected_address, strip_legal=False)
    a2 = _normalize_text(actual_address, strip_legal=False)

    name_score = round(SequenceMatcher(None, n1, n2).ratio() if (n1 or n2) else 0.0, 4)
    addr_score = round(SequenceMatcher(None, a1, a2).ratio() if (a1 or a2) else 0.0, 4)
    combined = round((0.5 * name_score) + (0.5 * addr_score), 4)
    return TraderMatchResult(
        matched=combined >= min_score and name_score >= (min_score * 0.8),
        name_score=name_score,
        address_score=addr_score,
        combined_score=combined,
        min_score=min_score,
    )


def _compute_worm_hash(seq: int, timestamp: str, prev_hash: str, payload: dict[str, Any]) -> str:
    canonical_payload = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    material = f"{seq}|{timestamp}|{prev_hash}|{canonical_payload}"
    return hashlib.sha256(material.encode("utf-8")).hexdigest().upper()


def append_worm_entry(
    vault_path: Path,
    payload: dict[str, Any],
    timestamp: str | None = None,
) -> WormEntry:
    """Append a hash-chained entry to a WORM JSONL audit vault."""
    existing_lines: list[str] = []
    if vault_path.exists():
        existing_lines = [
            line for line in vault_path.read_text(encoding="utf-8").splitlines() if line.strip()
        ]

    seq = len(existing_lines)
    prev_hash = ""
    if existing_lines:
        last_obj = json.loads(existing_lines[-1])
        prev_hash = str(last_obj["entry_hash"])

    ts = timestamp or datetime.now(UTC).isoformat()
    entry_hash = _compute_worm_hash(seq, ts, prev_hash, payload)
    entry = WormEntry(
        seq=seq,
        timestamp=ts,
        prev_hash=prev_hash,
        entry_hash=entry_hash,
        payload=payload,
    )
    with vault_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry.to_dict(), sort_keys=True) + "\n")
    return entry


def verify_worm_chain(vault_path: Path) -> WormVerificationResult:
    """Verify full hash-chain integrity of a WORM JSONL audit vault."""
    if not vault_path.exists():
        return WormVerificationResult(
            valid=False,
            entry_count=0,
            head_hash="",
            errors=("WORM vault file does not exist",),
        )

    lines = [
        line for line in vault_path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]
    errors: list[str] = []
    expected_prev = ""
    head_hash = ""

    for idx, line in enumerate(lines):
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"Line {idx}: JSON decode error: {exc}")
            continue

        if obj.get("seq") != idx:
            errors.append(f"Line {idx}: expected seq {idx}, got {obj.get('seq')!r}")
        if str(obj.get("prev_hash", "")) != expected_prev:
            errors.append(
                f"Line {idx}: prev_hash mismatch (expected {expected_prev!r}, "
                f"got {obj.get('prev_hash')!r})"
            )

        payload = obj.get("payload")
        if not isinstance(payload, dict):
            errors.append(f"Line {idx}: payload must be a JSON object")
            continue

        recomputed = _compute_worm_hash(
            seq=int(obj.get("seq", -1)),
            timestamp=str(obj.get("timestamp", "")),
            prev_hash=str(obj.get("prev_hash", "")),
            payload=payload,
        )
        actual_hash = str(obj.get("entry_hash", ""))
        if actual_hash != recomputed:
            errors.append(f"Line {idx}: entry_hash tampered ({actual_hash} != {recomputed})")
        expected_prev = recomputed
        head_hash = recomputed

    return WormVerificationResult(
        valid=len(errors) == 0,
        entry_count=len(lines),
        head_hash=head_hash,
        errors=tuple(errors),
    )
