# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Hunter Hogan

"""Test the conversion between triangle cells and b-file indices."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from oeis_tools.triangle_index import (
    flatten_triangle,
    locate_index,
    locate_row,
)
from oeis_tools.triangles import (
    TRIANGLE_LAYOUTS,
    TriangleLayout,
    make_triangle,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence


@pytest.mark.parametrize(
    "triangle, row_length, row_start, offset, expected",
    (
        pytest.param(
            {2: (11, 13), 3: (17, 19, 23), 5: (29,)},
            int,
            2,
            1,
            {1: 11, 2: 13, 3: 17, 4: 19, 5: 23, 10: 29},
            id="triangle_dense",
        ),
        pytest.param(
            {
                2: (-9223372036854775808, 9223372036854775807),
                3: (0, -1, 9007199254740991),
            },
            int,
            2,
            1,
            {
                1: -9223372036854775808,
                2: 9223372036854775807,
                3: 0,
                4: -1,
                5: 9007199254740991,
            },
            id="triangle_int_64_edges",
        ),
        pytest.param(
            {
                2: (-9223372036854775809, 9223372036854775808),
                3: (9007199254740992, 9007199254740993, 2**100),
            },
            int,
            2,
            1,
            {
                1: -9223372036854775809,
                2: 9223372036854775808,
                3: 9007199254740992,
                4: 9007199254740993,
                5: 2**100,
            },
            id="triangle_beyond_int_64",
        ),
        pytest.param(
            {2: (11, 13), 3: (17, 19, 23), 5: (29,)},
            int,
            2,
            9223372036854775808,
            {
                9223372036854775808: 11,
                9223372036854775809: 13,
                9223372036854775810: 17,
                9223372036854775811: 19,
                9223372036854775812: 23,
                9223372036854775817: 29,
            },
            id="triangle_dense-offset_beyond_int_64",
        ),
    ),
)
def test_flatten_triangle(
    triangle: Mapping[int, Sequence[int]],
    row_length: Callable[[int], int],
    row_start: int,
    offset: int,
    expected: dict[int, int],
) -> None:
    """Leave a gap in the indices for each absent row and cell."""
    assert (
        flatten_triangle(triangle, row_length, row_start, offset) == expected
    )


@pytest.mark.parametrize(
    "index, row_length, row_start, offset, expected",
    (
        pytest.param(1, int, 2, 1, (2, 0), id="offset"),
        pytest.param(5, int, 2, 1, (3, 2), id="row_end"),
        pytest.param(6, int, 2, 1, (4, 0), id="row_first"),
        pytest.param(
            7, (1, 2, 0, 3).__getitem__, 0, 4, (3, 0), id="after_row_empty"
        ),
    ),
)
def test_locate_index(
    index: int,
    row_length: Callable[[int], int],
    row_start: int,
    offset: int,
    expected: tuple[int, int],
) -> None:
    """Count columns from zero, and skip a row without cells."""
    assert locate_index(index, row_length, row_start, offset) == expected


@pytest.mark.parametrize(
    "n, row_length, row_start, offset, expected",
    (
        pytest.param(2, int, 2, 1, range(1, 3), id="row_first"),
        pytest.param(4, int, 2, 1, range(6, 10), id="row_third"),
        pytest.param(
            2, (1, 2, 0, 3).__getitem__, 0, 4, range(7, 7), id="row_empty"
        ),
    ),
)
def test_locate_row(
    n: int,
    row_length: Callable[[int], int],
    row_start: int,
    offset: int,
    expected: range,
) -> None:
    """The range has one index for each cell of the complete row."""
    assert locate_row(n, row_length, row_start, offset) == expected


def test_flatten_triangle_edges() -> None:
    """Keep the supplied order, and accept a triangle without rows."""
    assert flatten_triangle({}, int, 2, 1) == {}
    assert list(flatten_triangle({3: (5,), 2: (7, 8, 9)}, int, 2, 1)) == [
        3,
        1,
        2,
    ]


def test_before_the_first_row() -> None:
    """Reject the rows and the indices before the first ones."""
    with pytest.raises(ValueError, match="Row 1 is before"):
        locate_row(1, int, 2, 1)
    with pytest.raises(ValueError, match="Row 1 is before"):
        flatten_triangle({3: (1,), 1: (5,)}, int, 2, 1)
    with pytest.raises(ValueError, match="Index 0 is before"):
        locate_index(0, int, 2, 1)


def test_flatten_triangle_measures_each_row_once() -> None:
    """The time grows with the rows, not with their square."""
    calls: list[int] = []

    def row_length(n: int) -> int:
        calls.append(n)
        return 1

    flatten_triangle(dict.fromkeys(range(100), (0,)), row_length, 0, 0)
    assert len(calls) <= 200


@pytest.mark.parametrize("layout", TRIANGLE_LAYOUTS.values())
def test_registered_layouts(layout: TriangleLayout) -> None:
    """Go from a flat sequence to its rows and back."""
    where = (layout.row_length, layout.row_start, layout.offset)
    terms = {layout.offset + i: i * i for i in range(100)}
    triangle = make_triangle(
        terms.values(), layout.row_length, layout.row_start
    )
    assert flatten_triangle(triangle, *where) == terms
    for index, term in terms.items():
        n, column = locate_index(index, *where)
        assert triangle[n][column] == term
        assert locate_row(n, *where)[column] == index
