# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2025 Enrique Pérez Herrero

"""Tests for utility helpers in ``oeis_tools.utils``."""

from unittest.mock import Mock

import pytest
import requests

from oeis_tools.utils import (
    OEIS_URL,
    check_id,
    extract_oeis_ids,
    oeis_available,
    oeis_bfile,
    oeis_keyword_description,
    oeis_total_sequences,
    oeis_url,
)


def test_check_id_accepts_valid_oeis_id():
    """Accept IDs that match the OEIS pattern."""
    assert check_id("A000001") is True


def test_check_id_rejects_invalid_oeis_ids():
    """Reject IDs with wrong prefix or wrong length/characters."""
    assert check_id("A12345") is False
    assert check_id("B000001") is False
    assert check_id("A0000012") is False
    assert check_id("A12ABC") is False


def test_check_id_rejects_non_string_values():
    """Reject non-string inputs instead of raising type errors."""
    assert check_id(None) is False
    assert check_id(12345) is False


def test_oeis_bfile_builds_expected_filename():
    """Build the expected OEIS b-file filename from a valid ID."""
    assert oeis_bfile("A000045") == "b000045.txt"


def test_oeis_bfile_raises_for_invalid_id():
    """Raise ``ValueError`` for the b-file of an invalid ID."""
    with pytest.raises(ValueError, match="Invalid OEIS ID"):
        oeis_bfile("A123")


def test_oeis_url_builds_supported_formats():
    """Generate valid OEIS URLs for default and known formats."""
    assert oeis_url("A000001") == f"{OEIS_URL}/A000001"
    assert (
        oeis_url("A000001", fmt="json")
        == f"{OEIS_URL}/search?q=id:A000001&fmt=json"
    )
    assert (
        oeis_url("A000001", fmt="text")
        == f"{OEIS_URL}/search?q=id:A000001&fmt=text"
    )
    assert (
        oeis_url("A000001", fmt="bfile") == f"{OEIS_URL}/A000001/b000001.txt"
    )
    assert (
        oeis_url("A000001", fmt="graph") == f"{OEIS_URL}/A000001/graph?png=1"
    )


def test_oeis_url_normalizes_format_strings():
    """Normalize format values: trim spaces and lowercase."""
    assert (
        oeis_url("A000001", fmt=" JSON ")
        == f"{OEIS_URL}/search?q=id:A000001&fmt=json"
    )


def test_oeis_url_falls_back_to_default_for_unknown_format():
    """Use the default entry URL when an unknown format is provided."""
    assert oeis_url("A000001", fmt="unknown") == f"{OEIS_URL}/A000001"


def test_oeis_keyword_description_returns_expected_description():
    """Return wiki description text for a known OEIS keyword tag."""
    assert oeis_keyword_description("nonn") == (
        "Displayed terms are nonnegative (later terms may still become "
        "negative)."
    )


def test_oeis_keyword_description_normalizes_and_handles_unknown():
    """Normalize case/whitespace and return None for unknown tags."""
    assert oeis_keyword_description("  EASY  ") == (
        "It is easy to produce terms of this sequence."
    )
    assert oeis_keyword_description("not-a-tag") is None
    assert oeis_keyword_description("") is None


def test_oeis_keyword_description_returns_none_for_none_input():
    """Return None when keyword_tag is None."""
    assert oeis_keyword_description(None) is None


@pytest.mark.parametrize(
    "text, expected",
    (
        (
            "Check A000045 and A000001, also A000045 again",
            ["A000045", "A000001"],
        ),
        (["Cf. A000032.", "A000045, A000032"], ["A000032", "A000045"]),
        ("no IDs here", []),
        ("", []),
        (None, []),
    ),
)
def test_extract_oeis_ids(text, expected):
    assert extract_oeis_ids(text) == expected


def test_oeis_available(monkeypatch):
    get = Mock()
    monkeypatch.setattr("requests.get", get)
    assert oeis_available(timeout=2) is True
    assert get.call_args.kwargs == {"timeout": 2}


def test_oeis_not_available(monkeypatch):
    get = Mock(side_effect=requests.ConnectionError)
    monkeypatch.setattr("requests.get", get)
    assert oeis_available() is False

    refused = Mock()
    refused.raise_for_status.side_effect = requests.HTTPError("403")
    monkeypatch.setattr("requests.get", Mock(return_value=refused))
    assert oeis_available() is False


def test_oeis_total_sequences(monkeypatch):
    page = Mock(text="Last modified today.  Contains 403089 sequences.")
    get = Mock(return_value=page)
    monkeypatch.setattr("requests.get", get)
    assert oeis_total_sequences(timeout=2) == 403089
    get.assert_called_once_with("https://oeis.org", timeout=2)


def test_oeis_total_sequences_failures(monkeypatch):
    page = Mock(text="Something else")
    monkeypatch.setattr("requests.get", Mock(return_value=page))
    with pytest.raises(ValueError, match="number of sequences"):
        oeis_total_sequences()
    page.raise_for_status.side_effect = requests.HTTPError("403")
    with pytest.raises(requests.HTTPError):
        oeis_total_sequences()
