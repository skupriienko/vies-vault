# `vies-vault`

![Version](https://img.shields.io/badge/version-0.1.1-blue)
![License](https://img.shields.io/badge/license-Apache--2.0-green)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)

**Stop VAT audit clawbacks on zero-rated EU B2B invoices.**

When tax authorities audit intra-Community zero-rated supplies, a missing VIES consultation number, a domestic-only VAT check, or a subtle trader-address mismatch can trigger retroactive 19–27% VAT assessments plus penalties. `vies-vault` verifies EU VAT formats, validates VIES consultation receipts for cross-border eligibility, fuzzy-matches trader names and addresses, and seals every check into a tamper-evident, hash-chained WORM JSONL audit vault—with zero external dependencies.

## Verified Quickstart

```bash
pip install -e .
vies-vault validate-vat --vat DE123456789
python examples/01_quickstart.py
```

```python
from vies_vault import ViesReceipt, validate_eu_vat, verify_vies_receipt

assert validate_eu_vat("DE123456789").valid is True

receipt = ViesReceipt(
    request_identifier="WAPIAAAAX123456",
    requester_vat="PL1234567890",
    target_vat="DE123456789",
    valid_status=True,
    consultation_date="2026-12-08",
    trader_name="Acme GmbH",
    trader_address="Alexanderplatz 1, 10178 Berlin",
)
result = verify_vies_receipt(receipt)
assert result.valid and result.cross_border
```

## Technical Architecture & Specialist Reference

- **Zero-Dependency Python Core (`src/vies_vault/engine.py`)**: Pure-stdlib validation, normalization, fuzzy scoring, and SHA-256 hash-chained WORM JSONL persistence.
- **Data Contracts (`src/vies_vault/models.py`)**: Frozen, slotted dataclasses (`VatCheckResult`, `ViesReceipt`, `ViesVerificationResult`, `TraderMatchResult`, `WormEntry`, `WormVerificationResult`).
- **CLI & MCP (`src/vies_vault/cli.py`, `src/vies_vault/mcp_server.py`)**: Subcommands `validate-vat`, `verify-receipt`, `match-trader`, `append-worm`, `verify-worm`, and `check-license`.
- **Specification**: See [docs/spec.md](docs/spec.md).

## When NOT to Use

- Do not use `vies-vault` as a live SOAP/REST client to query the European Commission VIES endpoint directly; it verifies and archives receipts you have already obtained.
- Do not use it for non-EU VAT/GST jurisdictions (e.g., UK MTD, US sales tax, or Swiss MWST).

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/
