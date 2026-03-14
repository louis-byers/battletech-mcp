#!/usr/bin/env bash
set -euo pipefail

API_URL="${1:?Usage: $0 <api_url> <api_key>}"
API_KEY="${2:?Usage: $0 <api_url> <api_key>}"

echo "=== Test 1: tools/list ==="
RESPONSE=$(curl -s -w "\n%{http_code}" -X POST \
  -H "Content-Type: application/json" \
  -H "x-api-key: $API_KEY" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' \
  "$API_URL")
HTTP_CODE=$(echo "$RESPONSE" | tail -1)
BODY=$(echo "$RESPONSE" | sed '$d')
echo "Status: $HTTP_CODE"
echo "$BODY" | python -m json.tool 2>/dev/null || echo "$BODY"
[ "$HTTP_CODE" = "200" ] || { echo "FAIL: expected 200"; exit 1; }

echo ""
echo "=== Test 2: Reject missing API key ==="
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" -X POST \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' \
  "$API_URL")
echo "Status: $HTTP_CODE"
[ "$HTTP_CODE" = "403" ] || { echo "FAIL: expected 403"; exit 1; }

echo ""
echo "=== Test 3: sarna_opensearch tool call ==="
RESPONSE=$(curl -s -w "\n%{http_code}" -X POST \
  -H "Content-Type: application/json" \
  -H "x-api-key: $API_KEY" \
  -d '{
    "jsonrpc":"2.0","id":2,
    "method":"tools/call",
    "params":{"name":"sarna_opensearch","arguments":{"query":"Atlas","limit":3}}
  }' \
  "$API_URL")
HTTP_CODE=$(echo "$RESPONSE" | tail -1)
BODY=$(echo "$RESPONSE" | sed '$d')
echo "Status: $HTTP_CODE"
echo "$BODY" | python -m json.tool 2>/dev/null || echo "$BODY"
[ "$HTTP_CODE" = "200" ] || { echo "FAIL: expected 200"; exit 1; }

echo ""
echo "All tests passed."
