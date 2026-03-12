"""AWS Lambda entry point — wraps the FastMCP ASGI app with Mangum."""

from mangum import Mangum

from sarna_mcp.server import mcp

asgi_app = mcp.streamable_http_app()
handler = Mangum(asgi_app, lifespan="auto")
