"""Neutralise untrusted log text (SR-PAR-01, T-03, T-04).

Control characters, terminal escapes and bidirectional/invisible formatting characters are
replaced by visible escape sequences (e.g. ESC becomes the four characters \\x1b). Evidence
is preserved, nothing can forge lines or terminal output, and NUL (which PostgreSQL cannot
store in text) is handled. HTML encoding is a separate step done when rendering.
"""

import re

# C0 controls except TAB (the line is already split on LF), DEL, C1 controls, and the
# characters used for "Trojan Source" style display spoofing and invisible text.
_UNSAFE = re.compile(
    "[\x00-\x08\x0a-\x1f\x7f-\x9f\u061c\u180e\u200b-\u200f\u2028-\u202e\u2060-\u206f\ufeff\ufff9-\ufffb]"
)


def _escape(match: re.Match) -> str:
    code = ord(match.group())
    return f"\\x{code:02x}" if code <= 0xFF else f"\\u{code:04x}"


def neutralize(text: str) -> str:
    return _UNSAFE.sub(_escape, text)
