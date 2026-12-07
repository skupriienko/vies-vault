"""Fuzz tests for malformed VAT strings, missing WORM files, and MCP frames."""

from __future__ import annotations

import json
import random
from pathlib import Path

from vies_audit_vault import validate_eu_vat, verify_worm_chain
from vies_audit_vault.mcp_server import MAX_FRAME_BYTES, handle_request


def test_fuzz_random_vat_inputs_never_crash() -> None:
    rng = random.Random(101)
    chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789- "
    for _ in range(100):
        candidate = "".join(rng.choice(chars) for _ in range(rng.randint(0, 16)))
        res = validate_eu_vat(candidate)
        assert isinstance(res.valid, bool)


def test_fuzz_missing_or_corrupt_worm_vault(tmp_path: Path) -> None:
    assert verify_worm_chain(tmp_path / "missing.jsonl").valid is False
    bad = tmp_path / "bad.jsonl"
    bad.write_text("{corrupt-json\n", encoding="utf-8")
    assert verify_worm_chain(bad).valid is False


def test_fuzz_mcp_frame_guard_and_bad_json() -> None:
    oversized = "v" * (MAX_FRAME_BYTES + 1)
    err = handle_request(oversized)
    assert err is not None
    assert err["error"]["code"] == -32000

    bad = handle_request("{bad")
    assert bad is not None
    assert bad["error"]["code"] == -32700

    bad_rpc = handle_request(json.dumps({"jsonrpc": "1.0", "id": 1, "method": "ping"}))
    assert bad_rpc is not None
    assert bad_rpc["error"]["code"] == -32600
