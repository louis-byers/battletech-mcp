"""Entry point for `python -m sarna_mcp`."""

from sarna_mcp.server import mcp


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
