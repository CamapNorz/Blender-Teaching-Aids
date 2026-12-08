"""Keep compact Blender labels legible without splitting decimals or commands."""

import re
from unicodedata import east_asian_width

_TOKENS=re.compile(r"[+−-]?(?:\d+(?:\.\d+)?|\.\d+)[%°]?|[A-Za-z][A-Za-z0-9_.-]*|[^\S\n]+|.",re.UNICODE)


def columns(text):
    return sum(2 if east_asian_width(char) in {"F","W"} else 1 for char in text)


def wrap_tokens(text, limit, measure=columns):
    """Wrap by a caller's pixel/column measure; split only oversized tokens."""
    result=[]
    for paragraph in text.split("\n"):
        current=""
        for token in _TOKENS.findall(paragraph):
            if token.isspace():
                if current:
                    current+=token
                continue
            if current and measure(current+token)>limit:
                result.append(current.rstrip())
                current=""
            if measure(token)>limit:
                for char in token:
                    if current and measure(current+char)>limit:
                        result.append(current.rstrip())
                        current=""
                    current+=char
            else:
                current+=token
        result.append(current.rstrip())
    return result or [""]
