"""The golden set of bank and phone shapes: synthetic, labelled samples for the scoring test. pii-scan: synthetic

`python -m devkit_privacy.golden --write` rewrites `tests/fixtures/golden_pii.jsonl` of the plugin. One seed makes
the same file each time, so `test_golden.py` can check that the file is current. Each line has `text`, `kind`
(`iban`, `card`, `account`, `phone` or `none`) and `case`, a short name of the shape. A `none` line is a hard
negative: a shape that looks like a kind but is not one.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections.abc import Callable
from pathlib import Path

from devkit_privacy.mask import find_pii

SEED = 20261212
PER_CASE = 20
FIXTURE = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "golden_pii.jsonl"
DIGITS = "0123456789"
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
IBAN_FORMATS = {"SE": "20d", "DE": "18d", "GB": "4a14d", "NL": "4a10d", "NO": "11d", "FI": "14d", "FR": "10d11c2d"}
CONTEXTS = ("Pay to {} today.", "{}", "name;{};120.50", '{{"value": "{}"}}', "See {}.")
Row = dict[str, str]
Make = Callable[[random.Random], str]


def _chars(rng: random.Random, spec: str) -> str:
    """Characters for a spec such as `4a14d`: a run of letters (a), digits (d) or both (c)."""
    out, count = [], ""
    for ch in spec:
        if ch.isdigit():
            count += ch
            continue
        pool = {"a": LETTERS, "d": DIGITS, "c": LETTERS + DIGITS}[ch]
        out += [rng.choice(pool) for _ in range(int(count))]
        count = ""
    return "".join(out)


def _iban(rng: random.Random, country: str, spec: str = "") -> str:
    """An IBAN with valid check digits. ``spec`` overrides the BBAN format, to make a wrong length."""
    bban = _chars(rng, spec or IBAN_FORMATS[country])
    number = int("".join(str(int(ch, 36)) for ch in bban + country + "00"))
    return f"{country}{98 - number % 97:02d}{bban}"


def _grouped(code: str, size: int = 4, sep: str = " ") -> str:
    return sep.join(code[i : i + size] for i in range(0, len(code), size))


def _luhn_digit(body: str) -> str:
    """The check digit for ``body``, from the textbook rule. It does not use the detector's own check."""
    doubled = [int(ch) * 2 if i % 2 == 0 else int(ch) for i, ch in enumerate(reversed(body))]
    return str(-sum(n - 9 if n > 9 else n for n in doubled) % 10)


def _luhn(rng: random.Random, head: str, length: int) -> str:
    body = head + "".join(rng.choice(DIGITS) for _ in range(length - len(head) - 1))
    return body + _luhn_digit(body)


def _not_luhn(rng: random.Random, head: str, length: int) -> str:
    good = _luhn(rng, head, length)
    return good[:-1] + str((int(good[-1]) + 1) % 10)


def _digits(rng: random.Random, n: int, first: str = "123456789") -> str:
    return rng.choice(first) + "".join(rng.choice(DIGITS) for _ in range(n - 1))


def _hex(rng: random.Random, n: int) -> str:
    return "".join(rng.choice("0123456789abcdef") for _ in range(n))


def _bad_iban(rng: random.Random) -> str:
    good = _iban(rng, rng.choice(list(IBAN_FORMATS)))
    return _grouped(good[:2] + f"{(int(good[2:4]) + 1) % 100:02d}" + good[4:])


POSITIVE: dict[str, dict[str, Make]] = {
    "iban": {
        "compact": lambda r: _iban(r, r.choice(list(IBAN_FORMATS))),
        "grouped": lambda r: _grouped(_iban(r, r.choice(list(IBAN_FORMATS)))),
        "labelled": lambda r: "IBAN: " + _grouped(_iban(r, "SE")),
        "lower-case": lambda r: _iban(r, "DE").lower(),
    },
    "card": {
        "visa-grouped": lambda r: _grouped(_luhn(r, "4", 16)),
        "visa-plain": lambda r: _luhn(r, "4", 16),
        "mastercard-dashed": lambda r: _grouped(_luhn(r, r.choice(["51", "52", "55"]), 16), sep="-"),
        "mastercard-2-series": lambda r: _grouped(_luhn(r, r.choice(["2221", "2500", "2720"]), 16)),
        "amex": lambda r: (lambda n: f"{n[:4]} {n[4:10]} {n[10:]}")(_luhn(r, r.choice(["34", "37"]), 15)),
    },
    "account": {
        "account-no": lambda r: "account no. " + _digits(r, 4) + "-" + _digits(r, 1) + " " + _grouped(_digits(r, 9), 3),
        "kontonummer": lambda r: "Kontonummer: " + _digits(r, 4) + " " + _digits(r, 2) + " " + _digits(r, 5),
        "konto-plain": lambda r: "konto " + _digits(r, 10),
        "account-number": lambda r: "Account number " + _digits(r, 8),
        "bankgiro": lambda r: (lambda n: f"bankgiro {n[:4]}-{n[4:]}")(_luhn(r, "5", 8)),
        "plusgiro": lambda r: (lambda n: f"plusgiro {n[:-1]}-{n[-1]}")(_luhn(r, "4", 7)),
    },
    "phone": {
        "mobile": lambda r: f"07{r.choice('0236')}-{_digits(r, 3)} {_digits(r, 2)} {_digits(r, 2)}",
        "mobile-compact": lambda r: "07" + r.choice("0236") + _digits(r, 7, DIGITS),
        "stockholm": lambda r: f"08-{_digits(r, 3)} {_digits(r, 3)} {_digits(r, 2)}",
        "regional": lambda r: f"031-{_digits(r, 2)} {_digits(r, 2)} {_digits(r, 2)}",
        "international": lambda r: f"+46 7{r.choice('0236')} {_digits(r, 3)} {_digits(r, 2)} {_digits(r, 2)}",
        "short-landline": lambda r: f"08-{_digits(r, 2)} {_digits(r, 2)} {_digits(r, 2)}",
    },
}

NEGATIVE: dict[str, Make] = {
    "iban-bad-check": _bad_iban,
    "product-code": lambda r: "".join(r.choice(LETTERS) for _ in range(2)) + _digits(r, 2) + " ABCD EFGH IJKL",
    "card-bad-luhn": lambda r: _grouped(_not_luhn(r, "4", 16)),
    "luhn-digits-other-prefix": lambda r: _luhn(r, r.choice("1789"), 16),
    "epoch-millis": lambda r: "17" + _digits(r, 11, DIGITS),
    "isbn": lambda r: "ISBN 978-" + _digits(r, 1) + "-" + _digits(r, 3) + "-" + _digits(r, 5) + "-" + _digits(r, 1),
    "amount": lambda r: f"total {_digits(r, 1)} {_digits(r, 3, DIGITS)} {_digits(r, 3, DIGITS)},{_digits(r, 2)} kr",
    "date": lambda r: f"20{r.randint(10, 30)}-{r.randint(1, 12):02d}-{r.randint(1, 28):02d}",
    "account-date": lambda r: f"account 20{r.randint(10, 30)}-{r.randint(1, 12):02d}-{r.randint(1, 28):02d}",
    "account-short": lambda r: "account " + _digits(r, 4),
    "account-word": lambda r: "account settings saved at " + _digits(r, 4),
    "accounting": lambda r: "accounting " + _grouped(_digits(r, 10)),
    "giro-bad-luhn": lambda r: (lambda n: f"bankgiro {n[:4]}-{n[4:]}")(_not_luhn(r, "5", 8)),
    "four-four-groups": lambda r: f"ref 0{_digits(r, 3, DIGITS)} {_digits(r, 4, DIGITS)}",
    "eight-digits": lambda r: "ref 0" + _digits(r, 7, DIGITS),
    "tab-split": lambda r: f"0{_digits(r, 2, DIGITS)} {_digits(r, 3, DIGITS)}\t{_digits(r, 4, DIGITS)}",
    "zero-date": lambda r: f"at 0{_digits(r, 3, DIGITS)}-{_digits(r, 2, DIGITS)}-{_digits(r, 2, DIGITS)}",
    "version": lambda r: f"v{r.randint(1, 9)}.{r.randint(0, 20)}.{r.randint(0, 99)}",
    "git-sha": lambda r: _hex(r, 40),
    "iban-unknown-country": lambda r: _iban(r, "ZZ", "20d"),
    "iban-wrong-length": lambda r: _iban(r, "SE", "19d"),
    "card-2-below-range": lambda r: _grouped(_luhn(r, "2026", 16)),
    "card-2-above-range": lambda r: _grouped(_luhn(r, "2800", 16)),
    "plain-ten-digits": lambda r: "order 0" + r.choice("1458") + _digits(r, 8, DIGITS),
    "near-mobile": lambda r: "order 07" + r.choice("1458") + _digits(r, 7, DIGITS),
    "hex-id-country-head": lambda r: r.choice(["de", "be", "ad"]) + _digits(r, 2, DIGITS) + _hex(r, 18),
}


def rows(seed: int = SEED) -> list[Row]:
    """All samples, in a fixed order: each positive case, then each negative case."""
    rng = random.Random(seed)  # noqa: S311
    out: list[Row] = []
    for kind, cases in POSITIVE.items():
        for case, make in cases.items():
            texts = [rng.choice(CONTEXTS).format(make(rng)) for _ in range(PER_CASE)]
            out += [{"text": text, "kind": kind, "case": case} for text in texts]
    for case, make in NEGATIVE.items():
        out += [{"text": make(rng), "kind": "none", "case": case} for _ in range(PER_CASE)]
    return out


KINDS = ("iban", "card", "account", "phone")


def _cell(expected: bool, hit: bool) -> str:
    if expected:
        return "tp" if hit else "fn"
    return "fp" if hit else "tn"


def score(samples: list[Row]) -> dict[str, dict[str, int]]:
    """True and false positives and negatives per kind. Only the kinds in ``KINDS`` count."""
    table = {k: dict.fromkeys(("tp", "fp", "fn", "tn"), 0) for k in KINDS}
    for sample in samples:
        found = set(find_pii(sample["text"]))
        for kind in KINDS:
            table[kind][_cell(sample["kind"] == kind, kind in found)] += 1
    return table


def misses(samples: list[Row]) -> list[str]:
    """The case name and the wrong kinds of each sample that the detector gets wrong. Never the text."""
    out = []
    for sample in samples:
        found = set(find_pii(sample["text"])) & set(KINDS)
        want = {sample["kind"]} - {"none"}
        if found != want:
            out.append(f"{sample['kind']}/{sample['case']}: found {sorted(found) or 'nothing'}")
    return out


def render(samples: list[Row]) -> str:
    return "".join(json.dumps(s, ensure_ascii=False) + "\n" for s in samples)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true", help="rewrite the fixture file")
    args = ap.parse_args(argv)
    text = render(rows())
    if args.write:
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(text, encoding="utf-8")
    print(f"golden: {text.count(chr(10))} samples{' written' if args.write else ''}")
    for kind, cells in score(rows()).items():
        print(f"{kind:8} tp {cells['tp']:3} fp {cells['fp']:3} fn {cells['fn']:3}")
    for line in misses(rows()):
        print(f"miss {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
