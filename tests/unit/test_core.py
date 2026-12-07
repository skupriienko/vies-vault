"""Unit tests for VIES VAT verifier, fuzzy matcher, WORM vault, and license guard."""

from __future__ import annotations

import hashlib
import hmac
from pathlib import Path

import pytest

from vies_audit_vault import (
    ViesReceipt,
    append_worm_entry,
    check_license,
    match_trader_address,
    validate_eu_vat,
    verify_vies_receipt,
    verify_worm_chain,
)


def test_validate_eu_vat_member_states() -> None:
    assert validate_eu_vat("DE 123456789").valid is True
    assert validate_eu_vat("NL123456789B01").valid is True
    assert validate_eu_vat("ESB12345674").valid is True
    assert validate_eu_vat("XI123456789").valid is True
    assert validate_eu_vat("US123456789").valid is False


def test_verify_vies_receipt_cross_border() -> None:
    rec = ViesReceipt(
        request_identifier="WAPIAAAA123456",
        requester_vat="ESB12345674",
        target_vat="DE123456789",
        valid_status=True,
        consultation_date="2026-12-07T14:00:00Z",
        trader_name="EuroTech GmbH",
        trader_address="Friedrichstrasse 100, 10117 Berlin",
    )
    res = verify_vies_receipt(rec)
    assert res.valid is True
    assert res.cross_border is True
    assert len(res.receipt_digest) == 64


def test_match_trader_address_strips_legal_suffixes() -> None:
    res = match_trader_address(
        expected_name="EuroTech GmbH",
        actual_name="EUROTECH",
        expected_address="Friedrichstrasse 100, Berlin",
        actual_address="Friedrichstrasse 100 Berlin",
    )
    assert res.matched is True
    assert res.name_score == 1.0


def test_worm_audit_vault_append_and_verify(tmp_path: Path) -> None:
    vault = tmp_path / "worm.jsonl"
    e1 = append_worm_entry(vault, {"vat": "DE123456789", "valid": True})
    e2 = append_worm_entry(vault, {"vat": "FRXX123456789", "valid": True})
    assert e2.prev_hash == e1.entry_hash
    res = verify_worm_chain(vault)
    assert res.valid is True
    assert res.entry_count == 2
    assert res.head_hash == e2.entry_hash


def test_license_guard_modes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("VIES_VAULT_ENFORCE_LICENSE", raising=False)
    assert check_license().authorized is True

    monkeypatch.setenv("VIES_VAULT_ENFORCE_LICENSE", "1")
    monkeypatch.delenv("VIES_VAULT_LICENSE", raising=False)
    assert check_license().authorized is False

    secret = "vies-secret"
    payload = "vies_vault_live_erp1"
    sig = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    monkeypatch.setenv("VIES_VAULT_SIGNING_SECRET", secret)
    assert check_license(f"{payload}.{sig}").authorized is True
    assert check_license(f"{payload}.bad").authorized is False
