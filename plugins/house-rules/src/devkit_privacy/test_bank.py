# pii-scan: synthetic
from __future__ import annotations

import pytest

from devkit_privacy.bank import iban_valid, luhn_valid
from devkit_privacy.mask import find_pii, mask

pytestmark = pytest.mark.req("PII-BANK")

IBAN_SE = "SE45 5000 0000 " + "0583 9825 7466"
IBAN_GB = "GB82WEST" + "12345698765432"
CARD = "4111 1111 " + "1111 1111"


@pytest.mark.parametrize("iban", [IBAN_SE, IBAN_SE.replace(" ", ""), IBAN_GB, "DE89 3704 0044 " + "0532 0130 00"])
def test_a_valid_iban_is_masked_whole(iban: str) -> None:
    result = mask(f"pay to {iban} today")
    assert result.text == "pay to [IBAN-1] today"
    assert result.counts == {"iban": 1}


def test_an_iban_with_a_bad_check_number_is_not_an_iban() -> None:
    wrong = IBAN_SE.replace("SE45", "SE46")
    assert "iban" not in find_pii(f"pay to {wrong}")


@pytest.mark.parametrize("text", ["ISO8601 timestamps", "model GPT4 v2", "AB12 CDEF GHIJ KLMN"])
def test_iban_shaped_words_are_not_ibans(text: str) -> None:
    assert find_pii(text) == {}


@pytest.mark.parametrize("card", [CARD, CARD.replace(" ", ""), CARD.replace(" ", "-"), "3782 822463 " + "10005"])
def test_a_card_number_that_passes_luhn_is_masked(card: str) -> None:
    result = mask(f"card {card} expired")
    assert result.text == "card [CARD-1] expired"
    assert result.counts == {"card": 1}


@pytest.mark.parametrize(
    "number",
    ["4111 1111 " + "1111 1112", "1700000000" + "123", "9111111111" + "111111"],
)
def test_digit_runs_that_fail_luhn_or_the_prefix_are_not_cards(number: str) -> None:
    assert "card" not in find_pii(f"ref {number}")


@pytest.mark.parametrize("size", [1, 2, 3, 5])
def test_a_row_of_short_numbers_is_not_a_card(size: int) -> None:
    card = CARD.replace(" ", "")
    row = " ".join(card[at : at + size] for at in range(0, len(card), size))
    assert "card" not in find_pii(f"rates {row} end")


def test_a_card_with_two_kinds_of_separator_is_not_a_card() -> None:
    assert "card" not in find_pii("ref " + CARD.replace(" ", "-", 1))


def test_a_card_after_a_short_number_is_still_masked() -> None:
    result = mask(f"row 25 {CARD} 30")
    assert result.text == "row 25 [CARD-1] 30"


@pytest.mark.parametrize("before", ["2026", "2025 2026", "3000 2026 5000"])
def test_a_card_after_numbers_of_four_digits_is_masked(before: str) -> None:
    assert mask(f"year {before} {CARD} end").text == f"year {before} [CARD-1] end"


def test_each_card_in_one_row_of_numbers_is_masked() -> None:
    other = "5555 5555 " + "5555 4444"
    assert mask(f"row 2026 {CARD} 2027 {other} 12 30").text == "row 2026 [CARD-1] 2027 [CARD-2] 12 30"


def test_a_longer_digit_run_that_starts_with_a_card_is_not_a_card() -> None:
    assert "card" not in find_pii("order " + CARD.replace(" ", "") + "2")


@pytest.mark.parametrize("digits", ["4222222222" + "222", "4111 1111 1111 " + "1111 110", "3056 930902 " + "5904"])
def test_a_card_of_13_19_or_14_digits_is_masked(digits: str) -> None:
    assert mask(f"card {digits} expired").counts == {"card": 1}


@pytest.mark.parametrize(
    "text",
    [
        "account no. 1234-5 " + "123 456 789",
        "Kontonummer: 8327-9 " + "123 456-7",
        "konto 5000 " + "123 45 67",
        "Account #9020 " + "123 4567",
    ],
)
def test_a_labelled_account_number_is_masked_and_the_label_stays(text: str) -> None:
    result = mask(text)
    assert result.counts == {"account": 1}
    assert result.text.endswith("[ACCOUNT-1]")
    assert result.text.split()[0] == text.split()[0]


@pytest.mark.parametrize("giro", ["bankgiro 5050-" + "1055", "Plusgiro: 4 " + "90 06-0"])
def test_a_giro_number_with_a_good_check_digit_is_an_account(giro: str) -> None:
    assert mask(giro).counts == {"account": 1}


def test_a_giro_number_with_a_bad_check_digit_is_not_an_account() -> None:
    assert "account" not in find_pii("bankgiro 5050-" + "1056")


@pytest.mark.parametrize(
    "text",
    ["account 2026-11-02", "account 123", "account settings saved", "konto 12 kr", "accounting 1234 5678 90"],
)
def test_dates_short_numbers_and_other_words_are_not_accounts(text: str) -> None:
    assert "account" not in find_pii(text)


def test_bank_tokens_are_not_found_again() -> None:
    masked = mask(f"{IBAN_SE}, {CARD}, account 1234-5 " + "123 456 789").text
    assert find_pii(masked) == {}


def test_iban_valid_and_luhn_valid_check_the_digits() -> None:
    assert iban_valid(IBAN_GB) and not iban_valid(IBAN_GB[:-1] + "3")
    assert luhn_valid(CARD.replace(" ", "")) and not luhn_valid("4111111111111112")


@pytest.mark.parametrize("iban", [IBAN_SE.lower(), IBAN_GB.lower()])
def test_a_lower_case_iban_is_masked(iban: str) -> None:
    assert mask(f"pay to {iban} today").counts == {"iban": 1}


def _with_check(country: str, bban: str) -> str:
    number = int("".join(str(int(ch, 36)) for ch in bban + country + "00"))
    return f"{country}{98 - number % 97:02d}{bban}"


def _luhn_complete(body: str) -> str:
    doubled = [int(ch) * 2 if i % 2 == 0 else int(ch) for i, ch in enumerate(reversed(body))]
    return body + str(-sum(n - 9 if n > 9 else n for n in doubled) % 10)


@pytest.mark.parametrize(
    "code", [_with_check("ZZ", "5" * 20), _with_check("SE", "5" * 19), _with_check("SE", "5" * 21)]
)
def test_an_iban_with_an_unknown_country_or_a_wrong_length_is_not_an_iban(code: str) -> None:
    assert iban_valid(code) is False
    assert "iban" not in find_pii(f"pay to {code}")


@pytest.mark.parametrize("head", ["2221", "2720"])
def test_a_mastercard_2_series_number_at_the_range_edge_is_a_card(head: str) -> None:
    assert mask(f"card {_luhn_complete(head + '0' * 11)} expired").counts == {"card": 1}


@pytest.mark.parametrize("head", ["2220", "2721"])
def test_a_luhn_valid_2_prefix_just_outside_the_mastercard_range_is_not_a_card(head: str) -> None:
    assert "card" not in find_pii(f"ref {_luhn_complete(head + '0' * 11)}")
