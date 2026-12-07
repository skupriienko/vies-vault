"""Integration tests for CLI subcommands and MCP 2026-07-28 stdio server."""

from __future__ import annotations

import io
import json
from pathlib import Path

from vies_audit_vault.cli import main as cli_main
from vies_audit_vault.mcp_server import MCP_PROTOCOL_VERSION, serve_stdio


def test_integration_cli_end_to_end(tmp_path: Path) -> None:
    assert cli_main(["validate-vat", "--vat", "DE123456789"]) == 0
    assert cli_main(["validate-vat", "--vat", "ZZ123"]) == 1

    rec_path = tmp_path / "receipt.json"
    rec_path.write_text(
        json.dumps(
            {
                "request_identifier": "WAPIAAAA123456",
                "requester_vat": "ESB12345674",
                "target_vat": "DE123456789",
                "valid_status": True,
                "consultation_date": "2026-12-07T14:00:00Z",
                "trader_name": "EuroTech GmbH",
                "trader_address": "Berlin",
            }
        ),
        encoding="utf-8",
    )
    assert cli_main(["verify-receipt", "--receipt-json", str(rec_path)]) == 0

    vault_path = tmp_path / "vault.jsonl"
    payload_path = tmp_path / "payload.json"
    payload_path.write_text(json.dumps({"receipt": "WAPIAAAA123456"}), encoding="utf-8")
    assert (
        cli_main(
            ["append-worm", "--vault-file", str(vault_path), "--payload-json", str(payload_path)]
        )
        == 0
    )
    assert cli_main(["verify-worm", "--vault-file", str(vault_path)]) == 0
    assert cli_main(["check-license"]) == 0


def test_integration_mcp_stdio_session(tmp_path: Path) -> None:
    vault_path = tmp_path / "mcp_vault.jsonl"
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "ping"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "validate_eu_vat", "arguments": {"vat": "DE123456789"}},
        },
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {
                "name": "append_worm_entry",
                "arguments": {"vault_path": str(vault_path), "payload": {"vat": "DE123456789"}},
            },
        },
    ]
    stdin = io.StringIO("\n".join(json.dumps(r) for r in requests) + "\n")
    stdout = io.StringIO()
    assert serve_stdio(stdin=stdin, stdout=stdout) == 0

    lines = [json.loads(line) for line in stdout.getvalue().splitlines() if line.strip()]
    assert len(lines) == 5
    assert lines[0]["result"]["protocolVersion"] == MCP_PROTOCOL_VERSION
    assert lines[1]["result"] == {}
    assert len(lines[2]["result"]["tools"]) >= 4
    assert lines[3]["result"]["structuredContent"]["valid"] is True
    assert lines[4]["result"]["structuredContent"]["seq"] == 0
