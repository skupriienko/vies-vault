"""Mutation-killing tests for VIES zero-rating and WORM tamper detection."""

from __future__ import annotations

import json
from pathlib import Path

from vies_audit_vault import (
    ViesReceipt,
    append_worm_entry,
    match_trader_address,
    verify_vies_receipt,
    verify_worm_chain,
)


def test_mutation_same_country_not_cross_border() -> None:
    rec = ViesReceipt(
        request_identifier="WAPIAAAA123456",
        requester_vat="DE123456789",
        target_vat="DE987654321",
        valid_status=True,
        consultation_date="2026-12-07T14:00:00Z",
        trader_name="Domestic GmbH",
        trader_address="Berlin",
    )
    res = verify_vies_receipt(rec)
    assert res.valid is False
    assert any("NOT_CROSS_BORDER" in err for err in res.errors)


def test_mutation_worm_tampering_detected(tmp_path: Path) -> None:
    vault = tmp_path / "tamper.jsonl"
    append_worm_entry(vault, {"vat": "DE123456789"})
    append_worm_entry(vault, {"vat": "FRXX123456789"})

    lines = vault.read_text(encoding="utf-8").splitlines()
    obj0 = json.loads(lines[0])
    obj0["payload"]["vat"] = "DE999999999"
    lines[0] = json.dumps(obj0)
    vault.write_text("\n".join(lines) + "\n", encoding="utf-8")

    res = verify_worm_chain(vault)
    assert res.valid is False
    assert any("entry_hash tampered" in err for err in res.errors)


def test_mutation_fuzzy_matcher_rejects_different_company() -> None:
    res = match_trader_address(
        "Alpha Logistics GmbH",
        "Omega Bakery SL",
        "Berlin",
        "Madrid",
        min_score=0.75,
    )
    assert res.matched is False
