# pii-scan: synthetic
from __future__ import annotations

import pytest

from devkit_privacy.mask import find_pii, mask
from devkit_privacy.pnr import is_valid_pnr, with_check_digit

pytestmark = pytest.mark.req("SH-PII")

FULL = with_check_digit("811218987")
D6, D4 = FULL[:6], FULL[6:]
FULL_WIDTH = str.maketrans({str(n): chr(0xFF10 + n) for n in range(10)})

FORMS = {
    "hyphen": f"{D6}-{D4}",
    "no separator": FULL,
    "plus": f"{D6}+{D4}",
    "12 digits with hyphen": f"19{D6}-{D4}",
    "full-width digits": f"{D6}-{D4}".translate(FULL_WIDTH),
    "space": f"{D6} {D4}",
    "no-break space": f"{D6}\u00a0{D4}",
    "hyphen with spaces": f"{D6} - {D4}",
    "12 digits with space": f"19{D6} {D4}",
    "en dash": f"{D6}\u2013{D4}",
    "no-break hyphen": f"{D6}\u2011{D4}",
    "minus sign": f"{D6}\u2212{D4}",
    "soft hyphen in digits": f"{D6[:3]}\u00ad{D6[3:]}-{D4}",
    "zero-width space after hyphen": f"{D6}-\u200b{D4}",
    "tab": f"{D6}\t{D4}",
    "12 digits with tab": f"19{D6}\t{D4}",
    "hyphen with tabs": f"{D6}\t-\t{D4}",
    "tab and space": f"{D6}\t {D4}",
    "3 spaces": f"{D6}   {D4}",
    "hyphen with 3 spaces on each side": f"{D6}   -   {D4}",
}
SEPARATORS = {
    "spaces": (0x09, 0x20, 0xA0, 0x1680, *range(0x2000, 0x200B), 0x202F, 0x205F, 0x3000),
    "dashes": (0x2B, 0x2D, *range(0x2010, 0x2016), 0x2212, 0xFE58, 0xFE63, 0xFF0B, 0xFF0D),
}
INVISIBLE_POINTS = (
    *(0xAD, 0x34F, 0x61C, 0x180E, 0xFEFF),
    *(*range(0x200B, 0x2010), *range(0x202A, 0x202F), *range(0x2060, 0x2065), *range(0x2066, 0x2070)),
)
WRONG = D4[:3] + str((int(D4[3]) + 1) % 10)
NO_DATE = with_check_digit("811318987")
NOT_A_PNR = {
    "two numbers with a space": f"{D6} {WRONG}",
    "two numbers with a no-break space": f"{D6}\u00a0{WRONG}",
    "two numbers with a spaced hyphen": f"{D6} - {WRONG}",
    "two numbers, 8 and 4 digits": f"19{D6} {WRONG}",
    "two numbers, first is no date": f"{NO_DATE[:6]} {NO_DATE[6:]}",
    "two numbers with a line break": f"{D6}\n{D4}",
    "two numbers with a tab": f"{D6}\t{WRONG}",
    "two numbers with 4 tabs": f"{D6}\t\t\t\t{D4}",
    "table row with a tab": f"{D6}\t{WRONG}\t{D6}",
    "two numbers with 4 spaces": f"{D6}    {D4}",
    "7 and 4 digits": f"1{D6} {D4}",
    "6 and 5 digits": f"{D6} {D4}1",
    "7 digits with an invisible character": f"1\u200b{D6}-{D4}",
    "5 last digits with an invisible character": f"{D6}-{D4}\u200b1",
    "date": "2026-11-02",
    "date and time": "2026-11-02 14:30",
    "date range": "2026-11-02 \u2013 2026-11-09",
    "version number": "v1.12.3",
    "version number with a build date": "1.12.3-20261102",
}
PHONES = {
    "mobile": "070-123 " + "45 67",
    "compact mobile": "070" + "1234567",
    "landline": "08-123 " + "456 78",
    "international": "+46 70 123 " + "45 67",
    "6 and 4 digits": "070123 " + "4567",
}
form = pytest.mark.parametrize("name", FORMS)


@form
def test_find_pii_finds_each_pasted_form(name: str) -> None:
    found = find_pii(f"id {FORMS[name]} ok") == {"pnr": 1}
    assert found, name


@form
def test_mask_replaces_the_whole_span_of_each_pasted_form(name: str) -> None:
    whole = mask(f"id {FORMS[name]} ok").text == "id [PNR-1] ok"
    assert whole, name


@form
def test_each_pasted_form_is_a_valid_number(name: str) -> None:
    valid = is_valid_pnr(FORMS[name])
    assert valid, name


@pytest.mark.parametrize("group", SEPARATORS)
def test_each_separator_character_joins_the_two_parts(group: str) -> None:
    missed = [f"U+{n:04X}" for n in SEPARATORS[group] if find_pii(f"id {D6}{chr(n)}{D4} ok") != {"pnr": 1}]
    assert missed == []


def test_each_invisible_character_is_ignored() -> None:
    texts = {n: f"id {D6[:2]}{chr(n)}{D6[2:]}-{D4} ok" for n in INVISIBLE_POINTS}
    missed = [f"U+{n:04X}" for n, text in texts.items() if mask(text).text != "id [PNR-1] ok"]
    assert missed == []


def test_invisible_characters_in_every_gap_are_part_of_the_span() -> None:
    dirty = "\u200b".join(f"19{D6}") + "\u00a0\u200d\u2011\ufeff " + "\u00ad\u2060".join(D4)
    clean = mask(f"id {dirty} ok").text == "id [PNR-1] ok"
    assert clean


def test_every_form_of_one_number_gets_one_token() -> None:
    result = mask(" ; ".join(FORMS.values()))
    same = result.text == " ; ".join(["[PNR-1]"] * len(FORMS)) and result.counts == {"pnr": 1}
    assert same


@pytest.mark.parametrize("name", NOT_A_PNR)
def test_text_that_is_not_a_personal_number_stays(name: str) -> None:
    text = f"see {NOT_A_PNR[name]} ok"
    kept = mask(text).text == text and find_pii(text) == {}
    assert kept, name


@pytest.mark.parametrize("name", PHONES)
def test_a_phone_number_stays_a_phone(name: str) -> None:
    result = mask(f"ring {PHONES[name]} idag")
    phone = result.text == "ring [PHONE-1] idag" and result.counts == {"phone": 1}
    assert phone, name


def test_one_last_digit_in_ten_makes_a_spaced_pair_a_personal_number() -> None:
    hits = [d for d in "0123456789" if find_pii(f"{D6} {D4[:3]}{d}")]
    assert len(hits) == 1


@pytest.mark.parametrize("dash", ["-", "\u2011", "\u2013", "\u2212"])
def test_a_dash_form_with_a_bad_check_digit_is_an_id(dash: str) -> None:
    as_id = mask(f"ref {D6}{dash}{WRONG}").text == "ref [ID-1]"
    assert as_id


def test_a_mask_token_between_two_numbers_does_not_join_them() -> None:
    assert find_pii(f"{D6} [PHONE-1] {D4}") == {}
