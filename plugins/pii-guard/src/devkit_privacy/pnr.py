from __future__ import annotations

import re

SPACES = r"[ \t\u00a0\u1680\u2000-\u200a\u202f\u205f\u3000]"
DASHES = r"[-+\u2010-\u2015\u2212\ufe58\ufe63\uff0b\uff0d]"
INVISIBLE = r"[\u00ad\u034f\u061c\u180e\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u206f\ufeff]"
_DIGIT = rf"\d{INVISIBLE}*"
_GAP = rf"(?:{SPACES}{INVISIBLE}*){{0,3}}"
PNR_RE = re.compile(
    rf"(?<!\d)(?<!\d{INVISIBLE})(?:{_DIGIT}{_DIGIT})?(?P<date>(?:{_DIGIT}){{6}})"
    rf"(?P<gap>{_GAP}(?:{DASHES}{INVISIBLE}*{_GAP})?)"
    rf"(?P<last>(?:{_DIGIT}){{3}}\d)(?!{INVISIBLE}*\d)"
)
_SPACE_RE = re.compile(SPACES)
COORDINATION_OFFSET = 60


def luhn_ok(digits: str) -> bool:
    total = 0
    for i, ch in enumerate(digits):
        n = int(ch) * (2 if i % 2 == 0 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0


def with_check_digit(nine: str) -> str:
    return next(nine + d for d in "0123456789" if luhn_ok(nine + d))


def _date_ok(yymmdd: str) -> bool:
    month, day = int(yymmdd[2:4]), int(yymmdd[4:6])
    if day > COORDINATION_OFFSET:
        day -= COORDINATION_OFFSET
    return 1 <= month <= 12 and 1 <= day <= 31


def ten_digits(m: re.Match[str]) -> str:
    return "".join(str(int(ch)) for ch in m["date"] + m["last"] if ch.isdecimal())


def has_space(m: re.Match[str]) -> bool:
    return _SPACE_RE.search(m["gap"]) is not None


def valid_digits(ten: str) -> bool:
    return _date_ok(ten[:6]) and luhn_ok(ten)


def is_valid_pnr(text: str) -> bool:
    m = PNR_RE.fullmatch(text.strip())
    return m is not None and valid_digits(ten_digits(m))
