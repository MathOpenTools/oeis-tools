# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Hunter Hogan

"""Test triangle helpers and lookups with offline b-files.

Contents
--------
Functions
        test_get_triangle
                Fill rows from A400429's offset through the first gap.
        test_get_triangle_cells
                Keep cell coordinates across missing b-file indices.
        test_get_triangle_diagonal
                Select A400429's diagonal j from the known cells.
        test_make_lookup_diagonal
                Select the cell at column `row_length(n) - j`.
        test_make_triangle
                Allow the last row to contain fewer terms.
        values_known
                Serve `request.param` as the uncached b-file.

The other tests cover layouts, IDs, the offset check and the cache.
"""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from itertools import starmap
from typing import TYPE_CHECKING
from unittest.mock import Mock

import pytest
import requests

from oeis_tools.triangles import (
    TRIANGLE_LAYOUTS,
    TriangleLayout,
    clear_triangle_cache,
    get_triangle,
    get_triangle_cells,
    get_triangle_diagonal,
    get_triangle_layout,
    get_triangle_terms,
    make_lookup_diagonal,
    make_triangle,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence


PASCAL = TriangleLayout(
    offset=0, row_length=lambda n: n + 1, row_start=0, column_start=0
)


@pytest.fixture(autouse=True)
def _empty_cache() -> Iterator[None]:
    """Start and end each test without cached terms."""
    clear_triangle_cache()
    yield
    clear_triangle_cache()


def serve(monkeypatch: pytest.MonkeyPatch, terms: Mapping[int, int]) -> Mock:
    """Serve `terms` as the b-file of every ID; return the mock."""
    text = "\n".join(starmap("{} {}".format, terms.items()))
    get = Mock(return_value=Mock(text=text))
    monkeypatch.setattr("requests.get", get)
    return get


@pytest.fixture
def values_known(
    monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> dict[int, int]:
    """Serve `request.param` as the uncached b-file."""
    serve(monkeypatch, request.param)
    return request.param


@pytest.mark.parametrize(
    "box_of_integers, expected",
    (
        pytest.param((), {}, id="empty"),
        pytest.param(
            (11, 13, 17, 19, 23),
            {2: [11, 13], 3: [17, 19, 23]},
            id="completeRows",
        ),
        pytest.param(
            (11, 13, 17, 19), {2: [11, 13], 3: [17, 19]}, id="partialLastRow"
        ),
    ),
)
def test_make_triangle(
    box_of_integers: Iterable[int], expected: dict[int, list[int]]
) -> None:
    """Allow the last row to contain fewer terms.

    Row 2 takes two terms, then row 3 takes up to three terms.
    """
    assert make_triangle(iter(box_of_integers), int, 2) == expected


@pytest.mark.parametrize(
    "triangle, diagonal_index, row_length, expected",
    (
        pytest.param(
            {2: (11, 13), 3: (17, 19, 23), 5: (29,)},
            1,
            int,
            {2: 13, 3: 23},
            id="triangleDense-1",
        ),
        pytest.param(
            {2: (11, 13), 3: (17, 19, 23), 5: (29,)},
            2,
            int,
            {2: 11, 3: 19},
            id="triangleDense-2",
        ),
        pytest.param(
            {2: (11, 13), 3: (17, 19, 23), 5: (29,)},
            0,
            int,
            {},
            id="triangleDense-0",
        ),
        pytest.param(
            {2: (11, 13), 3: (17, 19, 23), 5: (29,)},
            6,
            int,
            {},
            id="triangleDense-6",
        ),
        pytest.param(
            {
                2: (-9223372036854775808, 9223372036854775807),
                3: (0, -1, 9007199254740991),
            },
            1,
            int,
            {2: 9223372036854775807, 3: 9007199254740991},
            id="triangleInt64Edges-1",
        ),
        pytest.param(
            {
                2: (-9223372036854775809, 9223372036854775808),
                3: (9007199254740992, 9007199254740993, 2**100),
            },
            1,
            int,
            {2: 9223372036854775808, 3: 2**100},
            id="triangleBeyondInt64-1",
        ),
    ),
)
def test_make_lookup_diagonal(
    triangle: Mapping[int, Sequence[int]],
    diagonal_index: int,
    row_length: Callable[[int], int],
    expected: dict[int, int],
) -> None:
    """Select the cell at column `row_length(n) - j`.

    The samples have n cells in a complete row n, so `int` supplies
    the complete row length. Row 5 has only its first cell.
    """
    assert (
        make_lookup_diagonal(triangle, diagonal_index, row_length) == expected
    )


@pytest.mark.parametrize("oeis_id", ("A400429",))
@pytest.mark.parametrize(
    "values_known, expected",
    (
        pytest.param(
            {2: 601, 3: 607, 4: 613, 5: 617, 6: 619},
            {2: [601], 3: [607], 4: [613, 617], 5: [619]},
            id="sequenceHalf",
        ),
        pytest.param({2: 11, 5: 19}, {2: [11]}, id="gapAfterFirst"),
    ),
    indirect=["values_known"],
)
def test_get_triangle(
    values_known: dict[int, int],
    oeis_id: str,
    expected: Mapping[int, Sequence[int]],
) -> None:
    """Fill rows from A400429's offset through the first gap.

    Row n has floor(n/2) cells and the first row is n = 2. The last
    row retains any terms available before the first missing index.
    """
    assert get_triangle(oeis_id) == expected


@pytest.mark.parametrize("oeis_id", ("A400429",))
@pytest.mark.parametrize(
    "values_known",
    ({2: 601, 3: 607, 4: 613, 5: 617, 6: 619},),
    indirect=True,
    ids=["sequenceHalf"],
)
@pytest.mark.parametrize(
    "diagonal_index, expected",
    (
        pytest.param(1, {2: 601, 3: 607, 4: 617}, id="1"),
        pytest.param(2, {4: 613, 5: 619}, id="2"),
    ),
)
def test_get_triangle_diagonal(
    values_known: dict[int, int],
    oeis_id: str,
    diagonal_index: int,
    expected: dict[int, int],
) -> None:
    """Select A400429's diagonal j from the known cells.

    The one-based column is floor(n/2) - j + 1. Row 5 has only column 1,
    which belongs to diagonal 2.
    """
    assert get_triangle_diagonal(oeis_id, diagonal_index) == expected


@pytest.mark.parametrize("oeis_id", ("A400429",))
@pytest.mark.parametrize(
    "values_known, expected",
    (
        pytest.param(
            {2: 601, 3: 607, 4: 613, 5: 617, 6: 619},
            {(2, 1): 601, (3, 1): 607, (4, 1): 613, (4, 2): 617, (5, 1): 619},
            id="sequenceHalf",
        ),
        pytest.param(
            {2: 11, 5: 19}, {(2, 1): 11, (4, 2): 19}, id="gapAfterFirst"
        ),
    ),
    indirect=["values_known"],
)
def test_get_triangle_cells(
    values_known: dict[int, int],
    oeis_id: str,
    expected: dict[tuple[int, int], int],
) -> None:
    """Keep cell coordinates across missing b-file indices.

    A400429 starts at index 2 and column 1. Its row lengths are
    1, 1, 2, 2, so index 5 is row 4, column 2 even with missing terms.
    """
    assert get_triangle_cells(oeis_id) == expected


@pytest.mark.parametrize(
    "lookup",
    (
        get_triangle,
        get_triangle_cells,
        get_triangle_layout,
        lambda oeis_id: get_triangle_diagonal(oeis_id, 1),
    ),
)
def test_unregistered_triangle(lookup: Callable[[str], object]) -> None:
    with pytest.raises(ValueError, match="A000045 is not a registered.*Tri"):
        lookup("A000045")


@pytest.mark.parametrize("oeis_id", ("", "A45", "B000045", None))
def test_invalid_id(oeis_id: str) -> None:
    with pytest.raises(ValueError, match="Invalid OEIS ID"):
        get_triangle(oeis_id, PASCAL)


def test_id_ignores_case_and_spaces(monkeypatch: pytest.MonkeyPatch) -> None:
    get = serve(monkeypatch, {2: 601})
    assert get_triangle(" a400429 ") == get_triangle("A400429") == {2: [601]}
    get.assert_called_once()


def test_custom_layout(monkeypatch: pytest.MonkeyPatch) -> None:
    serve(monkeypatch, dict(enumerate((1, 1, 1, 1, 2, 1))))
    assert get_triangle("A007318", PASCAL) == {0: [1], 1: [1, 1], 2: [1, 2, 1]}
    assert get_triangle_diagonal("A007318", 2, PASCAL) == {1: 1, 2: 2}
    assert get_triangle_cells("A007318", PASCAL)[2, 1] == 2


def test_layout_ends_at_empty_row(monkeypatch: pytest.MonkeyPatch) -> None:
    """Stop at a row of length 0 instead of looping forever."""
    serve(monkeypatch, {1: 5, 2: 7})
    layout = TriangleLayout(1, lambda n: 1 if n == 1 else 0, 1, 1)
    assert get_triangle("A000045", layout) == {1: [5]}
    assert get_triangle_cells("A000045", layout) == {(1, 1): 5}


@pytest.mark.parametrize("lookup", (get_triangle, get_triangle_cells))
def test_wrong_offset(
    monkeypatch: pytest.MonkeyPatch, lookup: Callable[..., object]
) -> None:
    serve(monkeypatch, {1: 5, 2: 7})
    with pytest.raises(ValueError, match="starts at index 1.*offset 0"):
        lookup("A007318", PASCAL)


def test_layouts_are_immutable() -> None:
    with pytest.raises(FrozenInstanceError):
        TRIANGLE_LAYOUTS["A001263"].offset = 5
    with pytest.raises(TypeError):
        TRIANGLE_LAYOUTS["A000045"] = PASCAL


def test_cache_can_be_cleared(monkeypatch: pytest.MonkeyPatch) -> None:
    serve(monkeypatch, {2: 11})
    assert get_triangle_terms("A400429") == {2: 11}
    serve(monkeypatch, {2: 11, 3: 13})
    assert get_triangle_terms("A400429") == {2: 11}
    clear_triangle_cache()
    assert get_triangle_terms("A400429") == {2: 11, 3: 13}


def test_failed_download_is_retried(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "requests.get", Mock(side_effect=requests.ConnectionError)
    )
    assert get_triangle("A400429") == {}
    assert get_triangle_cells("A400429") == {}
    serve(monkeypatch, {2: 11})
    assert get_triangle("A400429") == {2: [11]}
