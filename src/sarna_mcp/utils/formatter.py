"""Response formatting helpers (JSON / Markdown)."""

import json
from typing import Any


def to_json(data: Any, *, indent: int = 2) -> str:
    return json.dumps(data, ensure_ascii=False, indent=indent)


def to_markdown_list(items: list[str], *, header: str = "") -> str:
    lines = [f"## {header}", ""] if header else []
    lines.extend(f"- {item}" for item in items)
    return "\n".join(lines)
