"""Bank identifiers in free text: IBAN, payment card and labelled account numbers.

Each kind has a check, so a random code or digit run rarely counts:

- iban: the ISO 13616 shape and the mod-97 check number.
- card: 13 to 19 digits that start with 3, 4, 5 or 6 and pass the Luhn check.
- account: 6 to 20 digits after a label such as "account no." or "kontonummer". A bankgiro or plusgiro
  number must also pass the Luhn check. A date after a label is not an account.
"""

from __future__ import annotations

import re
from collections.abc import Callable

Token = Callable[[str, str], str]
Step = tuple[re.Pattern[str], Callable[[re.Match[str]], str]]

IBAN_RE = re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,3})?\b")
CARD_RE = re.compile(r"(?<![\w-])[3-6](?:[ -]?\d){12,18}(?![\w-])")
ACCOUNT_RE = re.compile(
    r"\b(?P<label>account|acct|(?:bank)?konto(?:nr|nummer)?|bankgiro|plusgiro)\b"
    r"(?P<sep>(?:\s*(?:no\.?|nr\.?|number|#))?\s*:?\s*)"
    r"(?P<num>\d[\d -]{3,24}\d)(?![\w-])",
    re.IGNORECASE,
)
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
GIRO_LABELS = frozenset({"bankgiro", "plusgiro"})
ACCOUNT_DIGITS = (6, 20)
GIRO_DIGITS = (6, 8)
IBAN_MOD = 97


def iban_valid(text: str) -> bool:
    """True when ``text`` has the IBAN shape and its check number gives 1 modulo 97."""
    s = text.replace(" ", "").upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", s):
        return False
    return int("".join(str(int(ch, 36)) for ch in s[4:] + s[:4])) % IBAN_MOD == 1


def luhn_valid(digits: str) -> bool:
    """Luhn check over a digit string of any length, counted from the right."""
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = int(ch) * (2 if i % 2 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0


def _digits(text: str) -> str:
    return re.sub(r"\D", "", text)


def _iban(token: Token) -> Callable[[re.Match[str]], str]:
    def sub(m: re.Match[str]) -> str:
        text = m.group()
        head, _, tail = text.rpartition(" ")
        for code, rest in ((text, ""), (head, " " + tail)):
            if code and iban_valid(code):
                return token("iban", code.replace(" ", "")) + rest
        return text

    return sub


def _card(token: Token) -> Callable[[re.Match[str]], str]:
    def sub(m: re.Match[str]) -> str:
        digits = _digits(m.group())
        return token("card", digits) if luhn_valid(digits) else m.group()

    return sub


def _account_ok(label: str, num: str) -> bool:
    digits = _digits(num)
    if DATE_RE.fullmatch(num):
        return False
    if label.lower() in GIRO_LABELS:
        return GIRO_DIGITS[0] <= len(digits) <= GIRO_DIGITS[1] and luhn_valid(digits)
    return ACCOUNT_DIGITS[0] <= len(digits) <= ACCOUNT_DIGITS[1]


def _account(token: Token) -> Callable[[re.Match[str]], str]:
    def sub(m: re.Match[str]) -> str:
        if not _account_ok(m.group("label"), m.group("num")):
            return m.group()
        return m.group("label") + m.group("sep") + token("account", _digits(m.group("num")))

    return sub


def bank_steps(token: Token) -> list[Step]:
    """Mask steps for the bank kinds. They run before the steps for ids and phones."""
    return [(IBAN_RE, _iban(token)), (ACCOUNT_RE, _account(token)), (CARD_RE, _card(token))]
