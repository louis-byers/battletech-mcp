"""AWS Lambda entry point — wraps the FastMCP ASGI app with Mangum.

Each invocation creates a fresh ASGI app because the MCP SDK's session
manager is single-use. The FastMCP instance and tool registrations are
reused across warm invocations; only the Starlette wrapper is recreated.
"""

from mangum import Mangum

from sarna_mcp.server import mcp

# Lambda sits behind API Gateway — no DNS rebinding risk.
mcp.settings.transport_security.enable_dns_rebinding_protection = False
# Return plain JSON instead of SSE streams (Lambda can't stream).
mcp.settings.json_response = True
# Stateless mode — no persistent sessions across invocations.
mcp.settings.stateless_http = True


def handler(event, context):
    # Fresh app per invocation: the session manager is one-shot.
    mcp._session_manager = None
    asgi_app = mcp.streamable_http_app()
    mangum_handler = Mangum(asgi_app, lifespan="auto")
    return mangum_handler(event, context)
