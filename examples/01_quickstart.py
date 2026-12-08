"""Quickstart example for vies-vault: EU VAT validation, VIES receipt verification, fuzzy match, and WORM vault."""

from __future__ import annotations

import tempfile
from pathlib import Path

from vies_vault import (
    ViesReceipt,
    append_worm_entry,
    match_trader_address,
    validate_eu_vat,
    verify_vies_receipt,
    verify_worm_chain,
)


def main() -> None:
    vat_res = validate_eu_vat("DE123456789")
    print("VAT check:", vat_res.to_dict())

    receipt = ViesReceipt(
        request_identifier="WAPIAAAAX123456",
        requester_vat="PL1234567890",
        target_vat="DE123456789",
        valid_status=True,
        consultation_date="2026-12-08",
        trader_name="Acme GmbH",
        trader_address="Alexanderplatz 1, 10178 Berlin",
    )
    ver_res = verify_vies_receipt(receipt)
    print("Receipt verify:", ver_res.to_dict())

    match_res = match_trader_address(
        expected_name="Acme GmbH",
        actual_name="ACME GMBH",
        expected_address="Alexanderplatz 1, 10178 Berlin",
        actual_address="Alexanderplatz 1 10178 Berlin DE",
    )
    print("Trader match:", match_res.to_dict())

    with tempfile.TemporaryDirectory() as tmp:
        vault_path = Path(tmp) / "vies_worm.jsonl"
        entry = append_worm_entry(
            vault_path,
            {"request_identifier": receipt.request_identifier, "digest": ver_res.receipt_digest},
        )
        print("WORM entry seq:", entry.seq, "hash:", entry.entry_hash)
        chain_res = verify_worm_chain(vault_path)
        print("WORM chain valid:", chain_res.valid, "count:", chain_res.entry_count)


if __name__ == "__main__":
    main()
