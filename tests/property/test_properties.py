"""Property-based invariant tests for EU VAT patterns, fuzzy matching, and WORM."""

from __future__ import annotations

from pathlib import Path

from vies_audit_vault import (
    EU_VAT_PATTERNS,
    append_worm_entry,
    match_trader_address,
    validate_eu_vat,
    verify_worm_chain,
)


def test_property_all_eu_prefixes_registered() -> None:
    assert len(EU_VAT_PATTERNS) == 28  # 27 EU + XI
    assert validate_eu_vat("XX123456789").valid is False


def test_property_fuzzy_matcher_symmetry() -> None:
    r1 = match_trader_address("Acme SL", "ACME", "Calle Mayor 1 Madrid", "CALLE MAYOR 1, MADRID")
    r2 = match_trader_address("ACME", "Acme SL", "CALLE MAYOR 1, MADRID", "Calle Mayor 1 Madrid")
    assert r1.combined_score == r2.combined_score


def test_property_worm_chain_scales_and_links(tmp_path: Path) -> None:
    vault = tmp_path / "chain.jsonl"
    prev = ""
    for i in range(8):
        entry = append_worm_entry(vault, {"seq": i, "vat": f"DE12345678{i}"})
        assert entry.prev_hash == prev
        prev = entry.entry_hash
    res = verify_worm_chain(vault)
    assert res.valid is True
    assert res.entry_count == 8
