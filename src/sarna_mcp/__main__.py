"""Entry point for `python -m sarna_mcp`."""

import argparse
import logging
import sys


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="sarna-mcp",
        description="MCP server for the Sarna.net BattleTech wiki",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable INFO-level logging to stderr.",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable DEBUG-level logging to stderr (very verbose).",
    )
    args = parser.parse_args()

    if args.debug:
        level = logging.DEBUG
    elif args.verbose:
        level = logging.INFO
    else:
        level = logging.WARNING

    logging.basicConfig(
        stream=sys.stderr,
        level=level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    # Import here so logging is configured before the module-level logger fires.
    from sarna_mcp.server import mcp

    mcp.run()


if __name__ == "__main__":
    main()
