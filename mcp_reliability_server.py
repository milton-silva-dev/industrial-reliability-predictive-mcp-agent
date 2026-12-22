"""MCP-like JSON-RPC 2.0 server over stdio, implemented with the Python standard library."""

from __future__ import annotations

import json
import sys
from typing import Any

from reliability_predictive_engine import ReliabilityEngine


ENGINE = ReliabilityEngine()


TOOLS = [
    {
        "name": "analyze_asset_telemetry",
        "description": "Analisa telemetria deterministica de um ativo ou da fabrica inteira.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "asset_id": {"type": "string", "description": "Ex.: AST-001. Opcional."}
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "predict_failure_risk",
        "description": "Calcula risco de falha e parada nao planejada para um ativo.",
        "inputSchema": {
            "type": "object",
            "properties": {"asset_id": {"type": "string"}},
            "required": ["asset_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "generate_maintenance_work_order",
        "description": "Gera uma ordem de manutencao com governanca human-in-the-loop.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "asset_id": {"type": "string"},
                "description": {"type": "string"},
                "emergency": {"type": "boolean", "default": False},
            },
            "required": ["asset_id"],
            "additionalProperties": False,
        },
    },
]


def json_rpc_error(request_id: Any, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def handle_request(request: dict) -> dict | None:
    if not isinstance(request, dict) or request.get("jsonrpc") != "2.0":
        return json_rpc_error(request.get("id"), -32600, "Invalid Request")

    request_id = request.get("id")
    method = request.get("method")
    params = request.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "industrial-reliability-mcp", "version": "1.0.0"},
            },
        }
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        try:
            if name == "analyze_asset_telemetry":
                result = ENGINE.analyze_asset_telemetry(arguments.get("asset_id"))
            elif name == "predict_failure_risk":
                result = ENGINE.predict_asset_failure_risk(arguments["asset_id"])
            elif name == "generate_maintenance_work_order":
                result = ENGINE.generate_maintenance_work_order(
                    arguments["asset_id"],
                    arguments.get("description"),
                    arguments.get("emergency", False),
                )
            else:
                return json_rpc_error(request_id, -32601, f"Tool not found: {name}")
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}],
                    "structuredContent": result,
                },
            }
        except (KeyError, ValueError) as exc:
            return json_rpc_error(request_id, -32602, str(exc))

    return json_rpc_error(request_id, -32601, f"Method not found: {method}")


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
            response = handle_request(request)
        except json.JSONDecodeError:
            response = json_rpc_error(None, -32700, "Parse error")
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
