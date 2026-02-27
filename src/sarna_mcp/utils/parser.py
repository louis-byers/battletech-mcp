"""Wikitext / infobox parsing using mwparserfromhell."""

import mwparserfromhell


def extract_infobox(wikitext: str, template_name: str | None = None) -> dict[str, str]:
    """Return a flat {field: value} dict from the first matching infobox template.

    If *template_name* is None the first template found is used.
    """
    wikicode = mwparserfromhell.parse(wikitext)
    for template in wikicode.filter_templates():
        name = template.name.strip()
        if template_name is None or name.lower() == template_name.lower():
            return {
                param.name.strip(): param.value.strip_code().strip()
                for param in template.params
            }
    return {}


def extract_plain_text(wikitext: str) -> str:
    """Strip all wiki markup and return plain text."""
    wikicode = mwparserfromhell.parse(wikitext)
    return wikicode.strip_code().strip()
