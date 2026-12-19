import pytest

from app.security.id_check import fingerprint_last4, matches, normalize_last4


KEY = "test-key-with-more-than-thirty-two-bytes"


def test_fingerprint_and_compare():
    stored = fingerprint_last4("1234", KEY)
    assert stored != "1234"
    assert matches("1234", stored, KEY)
    assert not matches("1235", stored, KEY)


def test_validation():
    with pytest.raises(ValueError):
        normalize_last4("12a4")
    with pytest.raises(ValueError):
        normalize_last4("12345")
