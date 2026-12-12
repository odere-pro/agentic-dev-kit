"""Mask PII in free text before any model call. Values become stable tokens like ``[PNR-1]``.

Kinds: iban, account, card (see ``bank``), pnr (valid personnummer), id (other 10+ digit runs), phone, email,
address, name.
Only kinds and counts leave this module; values never do.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cache
from importlib import resources

from devkit_privacy.bank import bank_steps
from devkit_privacy.pnr import PNR_RE, _valid_parts

EMAIL_RE = re.compile(r"(?<![\\\w.+-])[\w.+-]+@(?!v(?:\d+|N)\b)[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(
    r"(?<![\w-])(?:\+46 ?|0)\d{1,3}[ -]?\d{2,3}"
    r"(?:[ -]?\d{3}[ -]?\d{2}|(?:[ -]?\d{2}){2})"
    r"(?![\d-])"
)
SHORT_LANDLINE_RE = re.compile(r"0\d{1,3}-\d{2} \d{2} \d{2}")
PHONE_DIGITS = (9, 10)
MOBILE_RE = re.compile(r"07[02369]\d{7}")
STREET_RE = re.compile(r"\b[A-ZÅÄÖ][a-zåäö]+(?:gatan|vägen|väg|gränd|torget|backe|allé|stigen|plan)\s+\d+[A-Za-z]?\b")
POSTCODE_RE = re.compile(r"(?<!\d)\d{3}\s\d{2}\s+[A-ZÅÄÖ][a-zåäö]+")
LONG_DIGITS_RE = re.compile(r"(?<!\d)\d{10,}(?!\d)")
TOKEN_RE = re.compile(r"\[[A-Z]+-\d+\]")


@cache
def _names() -> frozenset[str]:
    raw = resources.files("devkit_privacy").joinpath("names.txt").read_text(encoding="utf-8")
    return frozenset(w.strip() for w in raw.splitlines() if w.strip() and not w.startswith("#"))


def _name_re() -> re.Pattern[str]:
    words = "|".join(sorted(_names(), key=len, reverse=True))
    return re.compile(rf"\b(?:{words})(?:\s+(?:{words}|[A-ZÅÄÖ][a-zåäö]+))?\b")


@dataclass
class MaskResult:
    text: str
    counts: dict[str, int] = field(default_factory=dict)


class _Tokens:
    def __init__(self) -> None:
        self.seen: dict[tuple[str, str], str] = {}
        self.counts: dict[str, int] = {}

    def token(self, kind: str, value: str) -> str:
        key = (kind, value)
        if key not in self.seen:
            self.counts[kind] = self.counts.get(kind, 0) + 1
            self.seen[key] = f"[{kind.upper()}-{self.counts[kind]}]"
        return self.seen[key]


def _id_or_mobile(value: str) -> str:
    """A plain run of 10 digits is an id, unless it has the shape of a mobile number: 070, 072, 073, 076 or 079."""
    return "phone" if MOBILE_RE.fullmatch(value) else "id"


def _pnr_or_id(tokens: _Tokens) -> Callable[[re.Match[str]], str]:
    def sub(m: re.Match[str]) -> str:
        kind = "pnr" if _valid_parts(m.group(1), m.group(2)) else _id_or_mobile(m.group())
        return tokens.token(kind, m.group(1) + m.group(2))

    return sub


def _phone(tokens: _Tokens) -> Callable[[re.Match[str]], str]:
    """A phone number has 9 or 10 national digits. Only `0N-NN NN NN` and its kin may have 8."""

    def sub(m: re.Match[str]) -> str:
        value = m.group()
        digits = re.sub(r"\D", "", value)
        national = "0" + digits[2:] if value.startswith("+46") else digits
        is_phone = PHONE_DIGITS[0] <= len(national) <= PHONE_DIGITS[1] or bool(SHORT_LANDLINE_RE.fullmatch(value))
        return tokens.token("phone", value) if is_phone else value

    return sub


def _steps(tokens: _Tokens) -> list[tuple[re.Pattern[str], Callable[[re.Match[str]], str]]]:
    def kind(name: str) -> Callable[[re.Match[str]], str]:
        return lambda m: tokens.token(name, m.group())

    return [
        *bank_steps(tokens.token),
        (EMAIL_RE, kind("email")),
        (PNR_RE, _pnr_or_id(tokens)),
        (LONG_DIGITS_RE, lambda m: tokens.token(_id_or_mobile(m.group()), m.group())),
        (PHONE_RE, _phone(tokens)),
        (STREET_RE, kind("address")),
        (POSTCODE_RE, kind("address")),
        (_name_re(), kind("name")),
    ]


def mask(text: str) -> MaskResult:
    """Return masked text and counts per kind. Order matters: bank ids first, then emails and ids before phones."""
    tokens = _Tokens()
    out = text
    for pattern, sub in _steps(tokens):
        out = pattern.sub(sub, out)
    return MaskResult(text=out, counts=dict(tokens.counts))


def find_pii(text: str) -> dict[str, int]:
    """Kinds and counts of PII left in ``text``. Tokens like ``[NAME-1]`` are not PII."""
    return mask(TOKEN_RE.sub(" ", text)).counts
