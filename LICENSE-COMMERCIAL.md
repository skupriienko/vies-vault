# Commercial License & Community Grant (`LICENSE-COMMERCIAL.md`)

**Copyright (c) 2026 Serhii Kupriienko (`vies-audit-vault`). All rights reserved.**

This repository operates under an **Open-Core Dual-Contour Model** combining an open-source core (**`Apache-2.0`**, [`LICENSE`](LICENSE)) with a commercial **Common Paper Software License Agreement (Version 1.0)** Cover Page for enterprise ERP and multi-tenant SaaS deployments.

## 1. Permanently Open-Source Core (`Apache-2.0`)

The following components remain permanently free and open-source under the **Apache License, Version 2.0**:
- Local CLI (`vies-audit-vault`) for EU VAT validation, VIES consultation receipt verification, fuzzy trader-address matching, and hash-chained WORM ledger verification.
- Pure-Python 3.11+ stdlib engine (`vies_audit_vault.engine`).
- Local MCP stdio server (`vies-audit-vault-mcp`).

## 2. Commercial Enterprise Tier (`$199.00/mo` per Workspace)

A commercial license (`VIES_VAULT_LICENSE` token with `VIES_VAULT_ENFORCE_LICENSE=1`) is required for:
1. Organizations with **200+ employees** or **`>= $10M USD`** annual gross revenue running production EU VAT zero-rating audit pipelines.
2. Multi-tenant hosted SaaS or tax-automation platforms embedding `vies-audit-vault` for third-party merchants.

## 3. Community Seed Grant (`$0/mo`, `< 200` Employees)

Organizations with fewer than 200 employees and less than $10M USD annual gross revenue may self-host for internal VAT audit compliance at no cost (`VIES_VAULT_ENFORCE_LICENSE=0`).
