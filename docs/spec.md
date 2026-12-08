# `vies-vault` Technical Specification

## 1. Purpose
`vies-vault` provides deterministic pre-flight verification and tamper-evident archival for EU cross-border B2B VAT zero-rating (Article 138 of the EU VAT Directive). It prevents VAT audit clawbacks caused by invalid VAT formats, domestic-only consultations, trader name/address mismatches, or mutable consultation logs.

## 2. Core Components
- **EU VAT Format Validator (`validate_eu_vat`)**: Normalizes and validates EU member-state VAT numbers against `EU_VAT_PATTERNS`.
- **VIES Receipt Verifier (`verify_vies_receipt`)**: Verifies `valid_status`, cross-border requirement (`requester_country != target_country`), non-empty `request_identifier`, and computes a deterministic SHA-256 `receipt_digest`.
- **Fuzzy Trader Matcher (`match_trader_address`)**: Normalizes and scores expected vs. VIES-returned trader name and address against `min_score` (default `0.75`).
- **Hash-Chained WORM Audit Vault (`append_worm_entry`, `verify_worm_chain`)**: Appends JSONL records linked via `prev_hash -> entry_hash` (SHA-256) and verifies full ledger integrity.
- **CLI & MCP Server**: `vies-vault` CLI (`validate-vat`, `verify-receipt`, `match-trader`, `append-worm`, `verify-worm`, `check-license`) and `vies-vault-mcp`.

## 3. Verification Invariants
1. Zero external network calls: verification operates offline on captured VIES consultation receipts.
2. Hash-chain integrity: any modification, deletion, or reordering of a WORM JSONL line invalidates `verify_worm_chain`.
3. Cross-border enforcement: `requester_vat` and `target_vat` must belong to distinct EU member states.
