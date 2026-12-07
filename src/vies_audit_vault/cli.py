"""CLI entrypoint for vies-audit-vault."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .engine import (
    append_worm_entry,
    match_trader_address,
    validate_eu_vat,
    verify_vies_receipt,
    verify_worm_chain,
)
from .license_guard import check_license
from .models import ViesReceipt


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vies-audit-vault",
        description="EU VAT Zero-Rating VIES Verifier & WORM Audit Vault",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_vat = sub.add_parser("validate-vat", help="Validate an EU VAT number")
    p_vat.add_argument("--vat", required=True)

    p_rec = sub.add_parser("verify-receipt", help="Verify a VIES receipt JSON file")
    p_rec.add_argument("--receipt-json", required=True, type=Path)

    p_mt = sub.add_parser("match-trader", help="Fuzzy match trader name & address")
    p_mt.add_argument("--expected-name", required=True)
    p_mt.add_argument("--actual-name", required=True)
    p_mt.add_argument("--expected-addr", required=True)
    p_mt.add_argument("--actual-addr", required=True)
    p_mt.add_argument("--min-score", type=float, default=0.75)

    p_app = sub.add_parser("append-worm", help="Append entry to WORM JSONL vault")
    p_app.add_argument("--vault-file", required=True, type=Path)
    p_app.add_argument("--payload-json", required=True, type=Path)

    p_ver = sub.add_parser("verify-worm", help="Verify WORM JSONL vault integrity")
    p_ver.add_argument("--vault-file", required=True, type=Path)

    p_lic = sub.add_parser("check-license", help="Check commercial license status")
    p_lic.add_argument("--token", default=None)

    return parser


def main(argv: list[str] | None = None) -> int:
    """Run CLI and return POSIX exit code."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "validate-vat":
        res = validate_eu_vat(args.vat)
        print(json.dumps(res.to_dict(), indent=2))
        return 0 if res.valid else 1

    if args.command == "verify-receipt":
        raw = json.loads(args.receipt_json.read_text(encoding="utf-8"))
        receipt = ViesReceipt(
            request_identifier=str(raw.get("request_identifier", "")),
            requester_vat=str(raw.get("requester_vat", "")),
            target_vat=str(raw.get("target_vat", "")),
            valid_status=bool(raw.get("valid_status", False)),
            consultation_date=str(raw.get("consultation_date", "")),
            trader_name=str(raw.get("trader_name", "")),
            trader_address=str(raw.get("trader_address", "")),
        )
        v_res = verify_vies_receipt(receipt)
        print(json.dumps(v_res.to_dict(), indent=2))
        return 0 if v_res.valid else 1

    if args.command == "match-trader":
        m_res = match_trader_address(
            expected_name=args.expected_name,
            actual_name=args.actual_name,
            expected_address=args.expected_addr,
            actual_address=args.actual_addr,
            min_score=args.min_score,
        )
        print(json.dumps(m_res.to_dict(), indent=2))
        return 0 if m_res.matched else 1

    if args.command == "append-worm":
        payload = json.loads(args.payload_json.read_text(encoding="utf-8"))
        entry = append_worm_entry(args.vault_file, payload)
        print(json.dumps(entry.to_dict(), indent=2))
        return 0

    if args.command == "verify-worm":
        w_res = verify_worm_chain(args.vault_file)
        print(json.dumps(w_res.to_dict(), indent=2))
        return 0 if w_res.valid else 1

    if args.command == "check-license":
        status = check_license(token=args.token)
        print(json.dumps(status.to_dict(), indent=2))
        return 0 if status.authorized else 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
