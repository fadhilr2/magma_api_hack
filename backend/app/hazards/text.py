"""MAGMA text → plain text. Removes markup only; the wording is never changed (C3)."""

import html
import re

import nh3

_BREAK = re.compile(r"<\s*br\s*/?\s*>", re.I)
_BLOCK_END = re.compile(r"<\s*/\s*(p|div|h[1-6]|tr|ol|ul)\s*>", re.I)  # </li> not needed: <li> starts a line
_LI_START = re.compile(r"<\s*li(\s[^>]*)?>", re.I)
_MANY_BLANK = re.compile(r"\n{3,}")


def to_plain_text(value: str | None) -> str | None:
    """Strip HTML tags, keep line structure, decode entities (&deg; → °).

    Block ends, list items and <br> become line breaks so items don't run together.
    """
    if value is None:
        return None
    text = _BREAK.sub("\n", value)
    text = _BLOCK_END.sub("\n", text)
    text = _LI_START.sub("\n", text)
    text = nh3.clean(text, tags=set())
    text = html.unescape(text).replace("\r\n", "\n").replace("\xa0", " ")
    lines = [line.rstrip() for line in text.split("\n")]
    return _MANY_BLANK.sub("\n\n", "\n".join(lines)).strip()
