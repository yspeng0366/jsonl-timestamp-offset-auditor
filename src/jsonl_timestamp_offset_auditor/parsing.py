"""Pure parsing functions for timestamps.

Scope note: this module parses ISO 8601 strings only. Bare epoch numbers
(seconds vs milliseconds) are deliberately NOT parsed here — detecting
mixed epoch units is the job of b69ca/json-time-unit-audit, a different
tool with a different mechanism.
"""

import re
from datetime import datetime

# A trailing offset label: +HH:MM, -HH:MM, or Z.
_OFFSET_RE = re.compile(r"([+-]\d{2}:\d{2}|Z)$")
_NAIVE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(\.\d+)?$")


def is_naive(value: str) -> bool:
    """Return True if the string is an ISO datetime with no offset label."""
    if not isinstance(value, str):
        return False
    stripped = value.strip()
    if _NAIVE_RE.match(stripped):
        return True
    if _OFFSET_RE.search(stripped):
        return False
    try:
        dt = datetime.fromisoformat(stripped.replace("Z", "+00:00"))
        return dt.tzinfo is None
    except ValueError:
        return False


def declared_offset_minutes(value: str) -> int | None:
    """Return the offset label written in the string, in minutes.

    +08:00 -> 480, -05:00 -> -300, Z -> 0. Returns None for naive strings,
    bare numbers, unparseable strings, and syntactically invalid offsets
    such as +99:99 (hours must be 0-23, minutes 0-59).
    """
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    if stripped.endswith("Z"):
        return 0
    match = _OFFSET_RE.search(stripped)
    if match:
        offset_str = match.group(1)
        if offset_str == "Z":
            return 0
        sign = 1 if offset_str[0] == "+" else -1
        hours, minutes = int(offset_str[1:3]), int(offset_str[4:6])
        if hours > 23 or minutes > 59:
            return None
        return sign * (hours * 60 + minutes)
    return None


def parse_timestamp(value: str) -> datetime | None:
    """Parse an ISO 8601 timestamp string, or return None if invalid.

    Bare epoch numbers are not timestamps for this tool and return None.
    Never raises on bad input.
    """
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    if not stripped:
        return None
    try:
        return datetime.fromisoformat(stripped.replace("Z", "+00:00"))
    except ValueError:
        return None
