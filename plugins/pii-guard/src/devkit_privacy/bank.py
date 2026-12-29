from __future__ import annotations

import re
from collections.abc import Callable

Token = Callable[[str, str], str]
Step = tuple[re.Pattern[str], Callable[[re.Match[str]], str]]

IBAN_RE = re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,3})?\b", re.IGNORECASE)
NUMBER_ROW_RE = re.compile(r"(?<![\w-])(?=[\d -]{13})\d+(?:[ -]\d+)*(?![\w-])")
CARD_RE = re.compile(
    r"(?<![\w-])(?=[2-6])(?:"
    r"\d{13,19}"
    r"|\d{4}([ -])\d{4}\1\d{4}\1(?:\d{4}\1\d{1,3}|\d{1,4})"
    r"|\d{4}([ -])\d{6}\2\d{4,5}"
    r")(?![\w-])"
)
CARD_DIGITS_MIN = 13
MASTERCARD_2 = (2221, 2720)
MASTERCARD_DIGITS = 16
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
IBAN_LENGTHS = {
    "AD": 24, "AE": 23, "AL": 28, "AT": 20, "AZ": 28, "BA": 20, "BE": 16, "BG": 22, "BH": 22, "BR": 29,
    "BY": 28, "CH": 21, "CR": 22, "CY": 28, "CZ": 24, "DE": 22, "DK": 18, "DO": 28, "EE": 20, "EG": 29,
    "ES": 24, "FI": 18, "FO": 18, "FR": 27, "GB": 22, "GE": 22, "GI": 23, "GL": 18, "GR": 27, "GT": 28,
    "HR": 21, "HU": 28, "IE": 22, "IL": 23, "IQ": 23, "IS": 26, "IT": 27, "JO": 30, "KW": 30, "KZ": 20,
    "LB": 28, "LC": 32, "LI": 21, "LT": 20, "LU": 20, "LV": 21, "MC": 27, "MD": 24, "ME": 22, "MK": 19,
    "MR": 27, "MT": 31, "MU": 30, "NL": 18, "NO": 15, "PK": 24, "PL": 28, "PS": 29, "PT": 25, "QA": 29,
    "RO": 24, "RS": 22, "SA": 24, "SC": 31, "SE": 24, "SI": 19, "SK": 24, "SM": 27, "ST": 25, "SV": 28,
    "TL": 23, "TN": 24, "TR": 26, "UA": 29, "VA": 22, "VG": 24, "XK": 20, "BI": 27, "DJ": 27, "FK": 18,
    "HN": 28, "LY": 25, "MN": 20, "NI": 28, "OM": 23, "RU": 33, "SD": 18, "SO": 23, "YE": 30,
}  # fmt: skip


def iban_valid(text: str) -> bool:
    s = text.replace(" ", "").upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", s) or IBAN_LENGTHS.get(s[:2]) != len(s):
        return False
    return int("".join(str(int(ch, 36)) for ch in s[4:] + s[:4])) % IBAN_MOD == 1


def luhn_valid(digits: str) -> bool:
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


def card_valid(digits: str) -> bool:
    if digits.startswith("2"):
        in_range = MASTERCARD_2[0] <= int(digits[:4]) <= MASTERCARD_2[1]
        return in_range and len(digits) == MASTERCARD_DIGITS and luhn_valid(digits)
    return luhn_valid(digits)


def _card_at(text: str) -> str:
    cut = max(text.rfind(" "), text.rfind("-"), 0)
    for code in (text, text[:cut]):
        digits = _digits(code)
        if len(digits) >= CARD_DIGITS_MIN and card_valid(digits):
            return code
    return ""


def _card(token: Token) -> Callable[[re.Match[str]], str]:
    def sub(m: re.Match[str]) -> str:
        row, out, done, start = m.group(), "", 0, 0
        while hit := CARD_RE.search(row, start):
            code = _card_at(hit.group())
            start = hit.start() + max(len(code), 1)
            if code:
                out += row[done : hit.start()] + token("card", _digits(code))
                done = start
        return out + row[done:]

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
    return [(IBAN_RE, _iban(token)), (ACCOUNT_RE, _account(token)), (NUMBER_ROW_RE, _card(token))]
