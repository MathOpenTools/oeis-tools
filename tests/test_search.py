# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero

"""Tests for ``oeis_tools.search``, without network access."""

from unittest.mock import Mock

import pytest
import requests

from oeis_tools import Sequence, oeis_search

FIBONACCI = {"number": 45, "name": "Fibonacci numbers", "data": "0,1,1,2"}
CATALAN = {"number": 108, "name": "Catalan numbers", "data": "1,1,2,5"}


@pytest.fixture
def get(monkeypatch):
    """Replace ``requests.get`` with a mock that finds two sequences."""
    mock = Mock()
    mock.return_value.json.return_value = [FIBONACCI, CATALAN]
    monkeypatch.setattr("requests.get", mock)
    return mock


def test_search_returns_complete_sequences_in_one_request(get):
    results = oeis_search("  keyword:core  ")
    assert all(isinstance(seq, Sequence) for seq in results)
    assert [seq.id for seq in results] == ["A000045", "A000108"]
    assert results[0].name == "Fibonacci numbers"
    assert results[1].data == [1, 1, 2, 5]
    get.assert_called_once_with(
        "https://oeis.org/search",
        params={
            "q": "keyword:core",
            "n": 10,
            "sort": "relevance",
            "fmt": "json",
        },
        timeout=10,
    )


@pytest.mark.parametrize(
    "terms", ([1, -2, 5], (1, -2, 5), iter([1, -2, 5])), ids=str
)
def test_search_joins_terms(get, terms):
    oeis_search(terms, limit=100, sort="number", timeout=3)
    params = get.call_args.kwargs["params"]
    assert (params["q"], params["n"], params["sort"]) == (
        "1,-2,5",
        100,
        "number",
    )
    assert get.call_args.kwargs["timeout"] == 3


def test_search_never_returns_more_than_limit(get):
    assert len(oeis_search("fibonacci", limit=1)) == 1


@pytest.mark.parametrize(
    "query, options, message",
    (
        ("", {}, "empty"),
        ("   ", {}, "empty"),
        ([], {}, "empty"),
        ("fibonacci", {"limit": 0}, "limit"),
        ("fibonacci", {"limit": 101}, "limit"),
        ("fibonacci", {"sort": "bogus"}, "sort"),
    ),
)
def test_search_rejects_wrong_arguments(get, query, options, message):
    with pytest.raises(ValueError, match=message):
        oeis_search(query, **options)
    get.assert_not_called()


def test_search_rejects_terms_that_are_not_integers(get):
    with pytest.raises(TypeError):
        oeis_search([1.5, 2])
    get.assert_not_called()


def test_search_without_results(get):
    get.return_value.json.return_value = None
    get.return_value.text = "Search: zzqqxx\nNo results.\n"
    assert oeis_search("zzqqxx") == []
    assert get.call_args.kwargs["params"] == {"q": "zzqqxx", "fmt": "text"}


def test_search_with_too_many_results(get):
    get.return_value.json.return_value = None
    get.return_value.text = "Too many results. Please narrow search.\n"
    with pytest.raises(ValueError, match="Too many results.*'the'"):
        oeis_search("the")


def test_search_propagates_http_errors(get):
    get.return_value.raise_for_status.side_effect = requests.HTTPError
    with pytest.raises(requests.HTTPError):
        oeis_search("fibonacci")


def test_sequence_without_entry(get):
    get.return_value.json.return_value = None
    with pytest.raises(ValueError, match="No OEIS entry found for A999999"):
        Sequence("A999999")
