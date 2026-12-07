# vies-audit-vault

Deterministic **EU Cross-Border VAT Zero-Rating VIES Consultation Receipt Verifier, Fuzzy Trader-Address Matcher, & Hash-Chained WORM Audit Vault**:
- **EU VAT Format Validator**: Validates 27 EU member states + `XI` (Northern Ireland) VAT number patterns.
- **VIES Consultation Receipt Verifier**: Verifies cross-border member-state distinction, consultation identifier, timestamp, and valid status.
- **Fuzzy Trader-Address Matcher**: Deterministic normalized token + sequence similarity matcher stripping legal entity suffixes (`GmbH`, `SL`, `B.V.`, `Ltd`, etc.).
- **Hash-Chained WORM Audit Vault**: Append-only SHA-256 hash-chained JSONL vault with tamper-evident chain verification.
- **MCP 2026-07-28 Stdio Server**: `vies-audit-vault-mcp` exposing 5 JSON-RPC 2.0 tools with a 4 MiB frame guard.

## Quick Start

```bash
PYTHONPATH=src python -m vies_audit_vault.cli validate-vat --vat DE123456789
PYTHONPATH=src pytest -W error
```
