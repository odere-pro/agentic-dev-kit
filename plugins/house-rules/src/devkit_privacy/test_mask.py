# pii-scan: synthetic
import pytest

from devkit_privacy.mask import find_pii, mask
from devkit_privacy.pnr import with_check_digit

pytestmark = pytest.mark.req("SH-PII")

PNR = with_check_digit("811218987")
TEXT = (
    f"Cust. Anna Lindqvist, {PNR[:6]}-{PNR[6:]}, tel 070-123 45 67, "
    "anna.l@example.se, Storgatan 12, 123 45 Uppsala. Late delivery 3 months. Invoice 2026-11-02."
)


def test_every_kind_is_masked() -> None:
    result = mask(TEXT)
    for raw in ("Lindqvist", PNR[6:], "070-123", "example.se", "Storgatan 12", "123 45"):
        assert raw not in result.text
    assert result.counts == {"name": 1, "pnr": 1, "phone": 1, "email": 1, "address": 2}


def test_free_text_and_dates_stay() -> None:
    result = mask(TEXT)
    assert "Late delivery 3 months" in result.text
    assert "2026-11-02" in result.text


def test_same_value_gets_the_same_token() -> None:
    result = mask(f"{PNR} and again {PNR}")
    assert result.text.count("[PNR-1]") == 2


def test_pnr_without_separator_and_twelve_digits_is_masked() -> None:
    assert "[PNR-1]" in mask(f"id 19{PNR}").text


def test_find_pii_on_masked_text_is_empty() -> None:
    assert find_pii(mask(TEXT).text) == {}


def test_find_pii_reports_kinds_never_values() -> None:
    found = find_pii(TEXT)
    assert set(found) >= {"pnr", "phone", "email"}
    assert all(isinstance(v, int) for v in found.values())


def test_long_digit_run_that_is_not_a_pnr_is_still_masked_as_id() -> None:
    assert "[ID-1]" in mask("ref 12345678901234").text


def test_escaped_newline_before_a_decorator_is_not_an_email() -> None:
    assert find_pii(r'"import httpx\n@pytest.mark.model\ndef test_a(): ..."') == {}


@pytest.mark.parametrize("prefix", ["+", "-", "++", "+-."])
def test_a_decorator_on_a_diff_line_is_not_an_email(prefix: str) -> None:
    line = prefix + "@pytest.mark.parametrize"
    assert find_pii(line) == {}
    assert mask(line).text == line


@pytest.mark.parametrize("prefix", ["+", "-", "+ ", "- "])
@pytest.mark.parametrize("local", ["a.person", "a", "7", "_a", "a+tag", "a-"])
def test_an_email_on_a_diff_line_is_still_masked(prefix: str, local: str) -> None:
    line = prefix + local + "@example.se"
    assert find_pii(line) == {"email": 1}
    assert "example.se" not in mask(line).text


GREP_PREFIXES = ["12-", "12:", "test_a.py-12-", "src/test_a.py-12-", "test_a.py-"]


@pytest.mark.parametrize("prefix", GREP_PREFIXES)
@pytest.mark.parametrize("name", ["pytest.mark.parametrize", "pytest.fixture"])
def test_a_decorator_on_a_grep_line_is_not_an_email(prefix: str, name: str) -> None:
    line = f"{prefix}@{name}"
    assert find_pii(line) == {}
    assert mask(line).text == line


@pytest.mark.parametrize("prefix", GREP_PREFIXES)
@pytest.mark.parametrize("local", ["a.person", "7", "a-person", "a12", "a-", "12-"])
def test_an_email_on_a_grep_line_is_still_masked(prefix: str, local: str) -> None:
    line = prefix + local + "@example.se"
    assert find_pii(line) == {"email": 1}
    assert "example.se" not in mask(line).text


def test_an_email_whose_name_part_looks_like_a_grep_line_number_is_masked() -> None:
    assert find_pii("12-" + "@example.se") == {"email": 1}


def test_prompt_file_names_are_not_emails() -> None:
    assert find_pii("see prompts/extract@v1.md, signature@v2.md, name@vN.md") == {}


def test_pnr_shaped_number_with_a_bad_check_digit_is_masked_as_id() -> None:
    wrong = PNR[:-1] + str((int(PNR[-1]) + 1) % 10)
    result = mask(f"ref {wrong[:6]}-{wrong[6:]}")
    assert result.text == "ref [ID-1]"
    assert result.counts == {"id": 1}


def test_long_digit_run_is_counted_as_id() -> None:
    assert mask("ref 12345678901234").counts == {"id": 1}


def test_two_numbers_with_the_same_last_four_digits_get_two_tokens() -> None:
    other = "08" + PNR[2:]
    result = mask(f"{PNR} and {other}")
    assert result.text == "[PNR-1] and [PNR-2]"
    assert result.counts == {"pnr": 2}


def test_a_token_glued_to_a_domain_is_not_an_email() -> None:
    assert find_pii("[ID-1]" + "@example.se") == {}


STOCKHOLM = ["08-123 " + "456 78", "08 123 " + "456 78", "08-123" + "45678", "+46 8 123 " + "456 78"]


@pytest.mark.parametrize("number", STOCKHOLM)
def test_stockholm_landline_is_masked_whole(number: str) -> None:
    result = mask(f"ring {number} idag")
    assert result.text == "ring [PHONE-1] idag" and result.counts == {"phone": 1}


@pytest.mark.parametrize("number", ["070-123 " + "45 67", "070-12" + "34567", "+46 70 123 " + "45 67"])
def test_mobile_number_is_still_masked_whole(number: str) -> None:
    assert mask(f"ring {number} idag").text == "ring [PHONE-1] idag"


@pytest.mark.parametrize("text", ["years 2019-2023", "from 1998 to 2024", "ECG 2026-11-02", "dose 0.5 mg 3 times"])
def test_years_dates_and_doses_are_not_phones(text: str) -> None:
    assert find_pii(text) == {}


@pytest.mark.req("PII-PHONE")
@pytest.mark.parametrize(
    "text",
    [
        "acct 0123 " + "4567",
        "ref 0123" + "4567",
        "at 0123-" + "45-67",
        "code 012 345\t" + "6789",
        "nr 0123 " + "4567 8",
    ],
)
def test_digit_groups_that_no_phone_number_uses_are_not_phones(text: str) -> None:
    assert "phone" not in find_pii(text)


@pytest.mark.req("PII-PHONE")
@pytest.mark.parametrize("number", ["08-12 " + "34 56", "031-12 " + "34 56", "0123-45 " + "67 89"])
def test_short_landlines_in_two_digit_groups_are_still_phones(number: str) -> None:
    assert mask(f"ring {number} idag").text == "ring [PHONE-1] idag"


@pytest.mark.req("PII-PHONE")
def test_a_plain_mobile_number_is_a_phone_and_other_plain_ten_digits_stay_ids() -> None:
    assert mask("ring 070" + "1234567 idag").counts == {"phone": 1}
    assert mask("order 0412" + "345678").counts == {"id": 1}
