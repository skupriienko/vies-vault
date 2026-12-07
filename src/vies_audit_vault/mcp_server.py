"""MCP 2026-07-28 stdio JSON-RPC 2.0 server for vies-audit-vault."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, TextIO

from . import __version__
from .engine import (
    append_worm_entry,
    match_trader_address,
    validate_eu_vat,
    verify_vies_receipt,
    verify_worm_chain,
)
from .models import ViesReceipt

MCP_PROTOCOL_VERSION = "2026-07-28"
MAX_FRAME_BYTES = 4 * 1024 * 1024  # 4 MiB guard

TOOLS: list[dict[str, Any]] = [
    {
        "name": "validate_eu_vat",
        "description": "Validate an EU member-state or XI VAT number format.",
        "inputSchema": {
            "type": "object",
            "properties": {"vat": {"type": "string"}},
            "required": ["vat"],
        },
    },
    {
        "name": "verify_vies_receipt",
        "description": "Verify a VIES consultation receipt for cross-border zero-rating.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "request_identifier": {"type": "string"},
                "requester_vat": {"type": "string"},
                "target_vat": {"type": "string"},
                "valid_status": {"type": "boolean"},
                "consultation_date": {"type": "string"},
                "trader_name": {"type": "string"},
                "trader_address": {"type": "string"},
            },
            "required": [
                "request_identifier",
                "requester_vat",
                "target_vat",
                "valid_status",
                "consultation_date",
                "trader_name",
            ],
        },
    },
    {
        "name": "match_trader_address",
        "description": "Fuzzy match invoice trader name and address against VIES record.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "expected_name": {"type": "string"},
                "actual_name": {"type": "string"},
                "expected_address": {"type": "string"},
                "actual_address": {"type": "string"},
                "min_score": {"type": "number"},
            },
            "required": ["expected_name", "actual_name", "expected_address", "actual_address"],
        },
    },
    {
        "name": "append_worm_entry",
        "description": "Append a hash-chained entry to a WORM JSONL audit vault.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "vault_path": {"type": "string"},
                "payload": {"type": "object"},
            },
            "required": ["vault_path", "payload"],
        },
    },
    {
        "name": "verify_worm_chain",
        "description": "Verify SHA-256 hash-chain integrity of a WORM JSONL audit vault.",
        "inputSchema": {
            "type": "object",
            "properties": {"vault_path": {"type": "string"}},
            "required": ["vault_path"],
        },
    },
]


def _jsonrpc_error(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def _jsonrpc_result(req_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name == "validate_eu_vat":
        return validate_eu_vat(str(args["vat"])).to_dict()

    if name == "verify_vies_receipt":
        receipt = ViesReceipt(
            request_identifier=str(args["request_identifier"]),
            requester_vat=str(args["requester_vat"]),
            target_vat=str(args["target_vat"]),
            valid_status=bool(args["valid_status"]),
            consultation_date=str(args["consultation_date"]),
            trader_name=str(args["trader_name"]),
            trader_address=str(args.get("trader_address", "")),
        )
        return verify_vies_receipt(receipt).to_dict()

    if name == "match_trader_address":
        return match_trader_address(
            expected_name=str(args["expected_name"]),
            actual_name=str(args["actual_name"]),
            expected_address=str(args["expected_address"]),
            actual_address=str(args["actual_address"]),
            min_score=float(args.get("min_score", 0.75)),
        ).to_dict()

    if name == "append_worm_entry":
        payload = args.get("payload")
        if not isinstance(payload, dict):
            raise ValueError("'payload' must be an object")
        return append_worm_entry(Path(str(args["vault_path"])), payload).to_dict()

    if name == "verify_worm_chain":
        return verify_worm_chain(Path(str(args["vault_path"]))).to_dict()

    raise KeyError(f"Unknown tool: {name}")


def handle_request(raw_line: str) -> dict[str, Any] | None:
    """Process a single JSON-RPC 2.0 request line."""
    if len(raw_line.encode("utf-8")) > MAX_FRAME_BYTES:
        return _jsonrpc_error(None, -32000, "Frame exceeds 4 MiB limit")

    try:
        msg = json.loads(raw_line)
    except json.JSONDecodeError as exc:
        return _jsonrpc_error(None, -32700, f"Parse error: {exc}")

    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
        return _jsonrpc_error(None, -32600, "Invalid JSON-RPC 2.0 request")

    req_id = msg.get("id")
    method = msg.get("method")
    params = msg.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        return _jsonrpc_result(
            req_id,
            {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {
                    "name": "vies-audit-vault-mcp",
                    "version": __version__,
                },
            },
        )

    if method == "ping":
        return _jsonrpc_result(req_id, {})

    if method == "tools/list":
        return _jsonrpc_result(req_id, {"tools": TOOLS})

    if method == "tools/call":
        if not isinstance(params, dict) or "name" not in params:
            return _jsonrpc_error(req_id, -32602, "Missing tool name")
        tool_name = str(params["name"])
        arguments = params.get("arguments") or {}
        if not isinstance(arguments, dict):
            return _jsonrpc_error(req_id, -32602, "Tool arguments must be an object")
        try:
            payload = _call_tool(tool_name, arguments)
        except KeyError as exc:
            return _jsonrpc_error(req_id, -32601, str(exc))
        except (ValueError, TypeError) as exc:
            return _jsonrpc_error(req_id, -32602, f"Invalid arguments: {exc}")
        return _jsonrpc_result(
            req_id,
            {
                "content": [{"type": "text", "text": json.dumps(payload)}],
                "structuredContent": payload,
                "isError": False,
            },
        )

    if req_id is None:
        return None
    return _jsonrpc_error(req_id, -32601, f"Method not found: {method}")


def serve_stdio(stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout) -> int:
    """Run MCP 2026-07-28 stdio loop until EOF."""
    while True:
        line = stdin.readline(MAX_FRAME_BYTES + 2)
        if not line:
            break
        stripped = line.rstrip("\r\n")
        if not stripped:
            continue
        response = handle_request(stripped)
        if response is not None:
            stdout.write(json.dumps(response) + "\n")
            stdout.flush()
    return 0


def main() -> int:
    """Entrypoint for vies-audit-vault-mcp."""
    return serve_stdio()


if __name__ == "__main__":
    raise SystemExit(main())
