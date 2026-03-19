#!/usr/bin/env python3
"""Local test harness for the Lambda handler.

Invokes the Mangum-wrapped handler with fake API Gateway proxy events
to verify MCP JSON-RPC responses work end-to-end.

Usage:
    python scripts/test_lambda_local.py

Set RUN_INTEGRATION=1 to also run tool-call tests against live sarna.net.
"""

import base64
import json
import os
import sys

from sarna_mcp.lambda_handler import handler


def make_apigw_event(body: dict, path: str = "/mcp") -> dict:
    """Build a minimal API Gateway REST API proxy event."""
    return {
        "httpMethod": "POST",
        "path": path,
        "resource": path,
        "headers": {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Host": "localhost",
        },
        "body": json.dumps(body),
        "isBase64Encoded": False,
        "queryStringParameters": None,
        "pathParameters": None,
        "stageVariables": None,
        "requestContext": {
            "resourcePath": path,
            "httpMethod": "POST",
            "path": path,
            "protocol": "HTTP/1.1",
            "stage": "test",
            "requestId": "test-request-id",
            "identity": {},
        },
    }


def run_test(name: str, event: dict) -> dict:
    """Invoke the handler and print the result."""
    print(f"\n=== {name} ===")
    response = handler(event, {})
    status = response.get("statusCode", "???")
    print(f"Status: {status}")
    body = response.get("body", "")
    if response.get("isBase64Encoded"):
        body = base64.b64decode(body).decode()
    try:
        parsed = json.loads(body)
        print(json.dumps(parsed, indent=2)[:2000])
        response["_parsed_body"] = parsed
    except (json.JSONDecodeError, TypeError):
        print(body[:2000] if body else "(empty body)")
    return response


def main() -> int:
    # --- Test 1: Initialize (required by MCP streamable HTTP) ---
    init_event = make_apigw_event({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "test-harness", "version": "0.1.0"},
        },
    })
    resp = run_test("Test 1: initialize", init_event)
    status = resp.get("statusCode", 0)
    if status != 200:
        print(f"FAIL: expected 200, got {status}")
        return 1

    # Extract session ID from response headers for subsequent requests
    headers = resp.get("headers", {})
    # multiValueHeaders may also contain it
    multi_headers = resp.get("multiValueHeaders", {})
    session_id = headers.get("mcp-session-id") or headers.get("Mcp-Session-Id")
    if not session_id and multi_headers:
        for key in ("mcp-session-id", "Mcp-Session-Id"):
            vals = multi_headers.get(key, [])
            if vals:
                session_id = vals[0]
                break
    print(f"Session ID: {session_id}")

    # --- Test 2: tools/list ---
    tools_event = make_apigw_event({
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/list",
        "params": {},
    })
    if session_id:
        tools_event["headers"]["mcp-session-id"] = session_id
    resp = run_test("Test 2: tools/list", tools_event)
    status = resp.get("statusCode", 0)
    if status != 200:
        print(f"FAIL: expected 200, got {status}")
        return 1

    body = resp.get("_parsed_body", {})
    tool_names = [t["name"] for t in body.get("result", {}).get("tools", [])]
    print(f"Tools found: {tool_names}")
    if "sarna_search" not in tool_names:
        print("FAIL: sarna_search not in tools list")
        return 1
    if len(tool_names) < 6:
        print(f"FAIL: expected 6+ tools, got {len(tool_names)}")
        return 1
    print(f"OK: {len(tool_names)} tools registered")

    # --- Test 3: tool call (integration, optional) ---
    if os.environ.get("RUN_INTEGRATION") == "1":
        call_event = make_apigw_event({
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "sarna_opensearch",
                "arguments": {"query": "Atlas", "limit": 3},
            },
        })
        if session_id:
            call_event["headers"]["mcp-session-id"] = session_id
        resp = run_test("Test 3: sarna_opensearch (integration)", call_event)
        status = resp.get("statusCode", 0)
        if status != 200:
            print(f"FAIL: expected 200, got {status}")
            return 1
        print("OK: tool call succeeded")
    else:
        print("\n=== Test 3: sarna_opensearch (SKIPPED — set RUN_INTEGRATION=1) ===")

    print("\n--- All tests passed. ---")
    return 0


if __name__ == "__main__":
    sys.exit(main())
