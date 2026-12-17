"""Test triangle helpers and lookups with offline b-files.

(AI generated docstring)

Contents
--------
Functions
        test_get_triangle
                Fill rows from A400429's offset through the first gap.
        test_get_triangle_cells
                Keep cell coordinates across missing b-file indices.
        test_get_triangle_diagonal
                Select A400429's diagonal j from the known cells.
        test_get_triangle_unknown
                Report the unregistered triangle ID in a KeyError.
        test_make_lookup_diagonal
                Select the cell at column `row_length(n) - j`.
        test_make_triangle
                Allow the last row to contain fewer terms.
        values_known
                Serve `request.param` as `oeis_id`'s uncached b-file.
"""

from __future__ import annotations

from itertools import starmap
from typing import TYPE_CHECKING
from unittest.mock import Mock

import pytest

from oeis_tools.triangles import (
    dictionary_triangle,
    get_triangle,
    get_triangle_cells,
    get_triangle_diagonal,
    make_lookup_diagonal,
    make_triangle,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping, Sequence


@pytest.fixture
def values_known(
    monkeypatch: pytest.MonkeyPatch,
    request: pytest.FixtureRequest,
    oeis_id: str,
) -> dict[int, int]:
    """Serve `request.param` as `oeis_id`'s uncached b-file.

    (AI generated docstring)
    """
    monkeypatch.setitem(dictionary_triangle[oeis_id], "values_known", {})
    monkeypatch.setattr(
        "requests.get",
        Mock(
            return_value=Mock(
                text="\n".join(starmap("{} {}".format, request.param.items()))
            )
        ),
    )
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

    (AI generated docstring)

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

    (AI generated docstring)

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

    (AI generated docstring)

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

    (AI generated docstring)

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

    (AI generated docstring)

    A400429 starts at index 2 and column 1. Its row lengths are
    1, 1, 2, 2, so index 5 is row 4, column 2 even with missing terms.
    """
    assert get_triangle_cells(oeis_id) == expected


def test_get_triangle_unknown() -> None:
    """Report the unregistered triangle ID in a KeyError.

    (AI generated docstring)
    """
    with pytest.raises(KeyError, match="^'A000045'$"):
        get_triangle("A000045")
