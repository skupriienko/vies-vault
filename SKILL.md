---
name: vies-audit-vault
description: Verify EU VAT numbers, VIES consultation receipts, fuzzy trader-address matches, and hash-chained WORM audit logs.
---

# vies-audit-vault

Zero-dependency Python 3.11+ engine for EU VAT zero-rating VIES evidence and WORM audit vaults.

## CLI Commands

- `vies-audit-vault validate-vat --vat <EU_VAT>`
- `vies-audit-vault verify-receipt --receipt-json <PATH>`
- `vies-audit-vault match-trader --expected-name <STR> --actual-name <STR> --expected-addr <STR> --actual-addr <STR> [--min-score <FLOAT>]`
- `vies-audit-vault append-worm --vault-file <JSONL> --payload-json <PATH>`
- `vies-audit-vault verify-worm --vault-file <JSONL>`
- `vies-audit-vault check-license [--token <TOKEN>]`

## MCP Server (`vies-audit-vault-mcp`)

Protocol: MCP `2026-07-28` stdio JSON-RPC 2.0 (4 MiB frame guard).
Tools: `validate_eu_vat`, `verify_vies_receipt`, `match_trader_address`, `append_worm_entry`, `verify_worm_chain`.
