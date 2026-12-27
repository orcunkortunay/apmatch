from datetime import date
from decimal import Decimal

import pytest

from apmatch.normalize import iban_is_valid, normalize_invoice_number, parse_date, parse_decimal


@pytest.mark.parametrize(
    ("text", "separator", "expected"),
    [
        ("1,234.50", None, "1234.50"), ("1.234,50", None, "1234.50"), ("1 234.50", None, "1234.50"),
        ("1,234", None, "1234"), ("1.234.567", None, "1234567"), ("12,5", None, "12.5"), ("€ 99", None, "99"),
        ("(12.00)", None, "-12.00"), ("12.00-", None, "-12.00"), ("-3.5", None, "-3.5"),
        ("1.234", ",", "1234"), ("1.234", ".", "1.234"), ("0,38", ",", "0.38"),
    ],
)  # fmt: skip
def test_numbers(text, separator, expected):
    assert parse_decimal(text, separator) == Decimal(expected)


@pytest.mark.parametrize("text", ["", "n/a", "-", "abc"])
def test_text_is_not_a_number(text):
    with pytest.raises(ValueError):
        parse_decimal(text)


def test_dates():
    assert parse_date("9 December 2026") == date(2026, 12, 9)
    assert parse_date("03/04/2026", "%d/%m/%Y") == date(2026, 4, 3)
    with pytest.raises(ValueError):
        parse_date("03/04/2026")  # 3 April or 4 March: refuse to guess


def test_iban():
    assert iban_is_valid("DE89 3704 0044 0532 0130 00")
    assert not iban_is_valid("DE89 3704 0044 0532 0130 01")
    assert not iban_is_valid("DE89")


def test_invoice_numbers_that_mean_the_same():
    same = ["INV-0042", "inv 42", "INV/00042", "INV42"]
    assert len({normalize_invoice_number(x) for x in same}) == 1
    assert normalize_invoice_number("INV-420") != normalize_invoice_number("INV-42")
    assert normalize_invoice_number("010/0261") == normalize_invoice_number("010-261")
