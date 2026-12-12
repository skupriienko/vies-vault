"""EU Cross-Border VAT Zero-Rating VIES Verifier & Hash-Chained WORM Audit Vault."""

from .engine import (
    EU_VAT_PATTERNS,
    append_worm_entry,
    match_trader_address,
    validate_eu_vat,
    verify_vies_receipt,
    verify_worm_chain,
)
from .license_guard import LicenseStatus, check_license
from .models import (
    TraderMatchResult,
    VatCheckResult,
    ViesReceipt,
    ViesVerificationResult,
    WormEntry,
    WormVerificationResult,
)

__all__ = [
    "EU_VAT_PATTERNS",
    "LicenseStatus",
    "TraderMatchResult",
    "VatCheckResult",
    "ViesReceipt",
    "ViesVerificationResult",
    "WormEntry",
    "WormVerificationResult",
    "append_worm_entry",
    "check_license",
    "match_trader_address",
    "validate_eu_vat",
    "verify_vies_receipt",
    "verify_worm_chain",
]

__version__ = "0.1.2"
