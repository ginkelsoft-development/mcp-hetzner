"""CLI entry point for the Hetzner MCP server.

Supports two transports:

    hetzner-mcp                   # stdio (default)
    hetzner-mcp --http             # streamable HTTP on 127.0.0.1:8765
    hetzner-mcp --http --port 9000 --host 0.0.0.0

Environment variables (also loadable from a .env file via --env-file):

    HCLOUD_TOKEN     Hetzner Cloud API token
    HDNS_TOKEN       Hetzner DNS API token
    HETZNER_TOKEN    Hetzner Storage Box API token
"""

from __future__ import annotations

import os
import sys

import click

from .server import Config, build_server, serialize_tool_catalogue


def _load_env_file(path: str) -> None:
    """Minimal .env loader (no python-dotenv dependency required)."""
    try:
        with open(path, encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = value
    except FileNotFoundError:
        pass


@click.command()
@click.option(
    "--http", "transport_http", is_flag=True,
    help="Run with streamable HTTP transport instead of stdio.",
)
@click.option(
    "--host", default="127.0.0.1",
    help="Host to bind when using --http. Default: 127.0.0.1",
)
@click.option(
    "--port", default=8765, type=int,
    help="Port to bind when using --http. Default: 8765",
)
@click.option(
    "--env-file", default=".env",
    help="Path to a .env file to load (silently skipped if missing).",
)
@click.option(
    "--list-tools", is_flag=True,
    help="Print all registered tool names as JSON and exit. No server is started.",
)
def main(
    transport_http: bool,
    host: str,
    port: int,
    env_file: str,
    list_tools: bool,
) -> None:
    """Run the Hetzner MCP server."""
    _load_env_file(env_file)

    cfg = Config.from_env()
    mcp = build_server(cfg)

    if list_tools:
        click.echo(serialize_tool_catalogue(mcp))
        return

    if transport_http or os.environ.get("HETZNER_MCP_TRANSPORT") == "http":
        # FastMCP's streamable HTTP transport spins up its own ASGI server.
        # We configure host/port via its settings before calling run().
        mcp.settings.host = host
        mcp.settings.port = port
        click.echo(
            f"Hetzner MCP server listening on http://{host}:{port}/mcp (streamable-http)",
            err=True,
        )
        mcp.run(transport="streamable-http")
    else:
        # stdio: silent, just speaks JSON-RPC over stdin/stdout.
        mcp.run(transport="stdio")


if __name__ == "__main__":  # pragma: no cover
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
