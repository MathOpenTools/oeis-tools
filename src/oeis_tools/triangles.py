# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Hunter Hogan

"""Read OEIS b-files by row, diagonal, or cell.

The first lookup downloads the b-file. Later lookups reuse its terms
until `clear_triangle_cache` is called.

The triangles in `TRIANGLE_LAYOUTS` need only their OEIS ID. Any other
triangle can be read by passing its `TriangleLayout`:

    >>> from oeis_tools.triangles import TriangleLayout, get_triangle
    >>> pascal = TriangleLayout(
    ...     offset=0,
    ...     row_length=lambda n: n + 1,
    ...     row_start=0,
    ...     column_start=0,
    ... )
    >>> get_triangle("A007318", pascal)[4]  # doctest: +SKIP
    [1, 4, 6, 4, 1]

Contents
--------
Classes
        TriangleLayout
                Describe how a b-file is arranged in rows.
Functions
        clear_triangle_cache
                Forget the downloaded terms.
        get_triangle
                Group consecutive b-file terms into triangle rows.
        get_triangle_cells
                Index known b-file terms by row and column.
        get_triangle_diagonal
                Select a diagonal from the triangle's known rows.
        get_triangle_layout
                Get the layout of a registered triangle.
        get_triangle_terms
                Get the b-file terms by index.
        make_lookup_diagonal
                Select diagonal cells using complete row lengths.
        make_triangle
                Group integers into numbered rows.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache, partial
from itertools import count, islice, takewhile, tee
from types import MappingProxyType
from typing import TYPE_CHECKING

from .bfile import BFile
from .utils import check_id

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence


@dataclass(frozen=True)
class TriangleLayout:
    """Describe how a b-file is arranged in rows.

    Attributes
    ----------
    offset : int
            Index of the first term in the b-file.
    row_length : Callable[[int], int]
            Number of cells in a complete row given its number. The
            triangle ends before the first row of length 0.
    row_start : int
            First row number.
    column_start : int
            First column number.
    """

    offset: int
    row_length: Callable[[int], int]
    row_start: int
    column_start: int


class _TermsUnavailableError(Exception):
    """Signal a failed download, so that it is not cached."""


def _length_n(n_row: int) -> int:
    """Return n cells for row n."""
    return n_row


def _length_n_plus_1(n_row: int) -> int:
    """Return n + 1 cells for row n."""
    return n_row + 1


def _length_n_minus_1(n_row: int) -> int:
    """Return n - 1 cells for row n."""
    return n_row - 1


def _length_half_down(n_row: int) -> int:
    """Return floor(n/2) cells for row n."""
    return n_row // 2


def _length_half_up(n_row: int) -> int:
    """Return ceiling(n/2) cells for row n."""
    return (n_row + 1) // 2


def make_triangle(
    box_of_integers: Iterable[int],
    row_length: Callable[[int], int],
    row_start: int,
) -> dict[int, list[int]]:
    """Group integers into numbered rows.

    Parameters
    ----------
    box_of_integers : Iterable[int]
            Consecutive terms in row order.
    row_length : Callable[[int], int]
            Number of cells in a complete row given its number.
    row_start : int
            First row number.

    Returns
    -------
    triangle : dict[int, list[int]]
            Nonempty rows up to the first empty row.
    """
    rows: Iterator[list[int]] = takewhile(
        bool,
        map(
            list,
            map(
                partial(islice, iter(box_of_integers)),
                map(row_length, count(row_start)),
            ),
        ),
    )
    return dict(enumerate(rows, row_start))


def make_lookup_diagonal(
    triangle: Mapping[int, Sequence[int]],
    diagonal_index: int,
    row_length: Callable[[int], int],
) -> dict[int, int]:
    """Select diagonal cells using complete row lengths.

    Parameters
    ----------
    triangle : Mapping[int, Sequence[int]]
            Complete rows or prefixes keyed by row number.
    diagonal_index : int
            Distance from the end of a complete row, starting at 1.
    row_length : Callable[[int], int]
            Number of cells in a complete row given its number.

    Returns
    -------
    diagonal : dict[int, int]
            Each available cell keyed by its row number.
    """

    def has_cell(n: int) -> bool:
        return row_length(n) - diagonal_index in range(len(triangle[n]))

    def get_cell(n: int) -> int:
        return triangle[n][row_length(n) - diagonal_index]

    keys_diagonal, keys_cells = tee(filter(has_cell, triangle))
    return dict(zip(keys_diagonal, map(get_cell, keys_cells), strict=True))


def _normalize_id(oeis_id: str) -> str:
    """Return the ID in upper case without outer spaces, if valid."""
    normalized = str(oeis_id).upper().strip()
    if not check_id(normalized):
        raise ValueError(f"Invalid OEIS ID: {oeis_id}")
    return normalized


def get_triangle_layout(oeis_id: str) -> TriangleLayout:
    """Get the layout of a registered triangle.

    Parameters
    ----------
    oeis_id : str
            Registered triangle ID, ignoring case and outer spaces.

    Returns
    -------
    layout : TriangleLayout
            Layout from `TRIANGLE_LAYOUTS`.

    Raises
    ------
    ValueError
            If the ID is invalid or the triangle is not registered.
    """
    normalized = _normalize_id(oeis_id)
    try:
        return TRIANGLE_LAYOUTS[normalized]
    except KeyError:
        raise ValueError(
            f"{normalized} is not a registered triangle; "
            "pass its TriangleLayout as the layout argument"
        ) from None


@lru_cache(maxsize=64)
def _load_terms(normalized_id: str) -> Mapping[int, int]:
    """Download the terms; a failure raises, so it is not cached."""
    b_file = BFile(normalized_id)
    if not b_file.indices or not b_file.data:
        raise _TermsUnavailableError(normalized_id)
    return MappingProxyType(
        dict(zip(b_file.indices, b_file.data, strict=True))
    )


def get_triangle_terms(oeis_id: str) -> Mapping[int, int]:
    """Get the b-file terms by index.

    Parameters
    ----------
    oeis_id : str
            OEIS ID, ignoring case and outer spaces.

    Returns
    -------
    terms : Mapping[int, int]
            Read-only terms keyed by their b-file index. If the
            download fails, it is empty and the next lookup tries
            again.

    Raises
    ------
    ValueError
            If the ID is invalid.
    """
    try:
        return _load_terms(_normalize_id(oeis_id))
    except _TermsUnavailableError:
        return MappingProxyType({})


def clear_triangle_cache() -> None:
    """Forget the downloaded terms; the next lookup downloads them."""
    _load_terms.cache_clear()


def _resolve(
    oeis_id: str, layout: TriangleLayout | None
) -> tuple[TriangleLayout, Mapping[int, int]]:
    """Return the layout to use and the terms, checking the offset."""
    if layout is None:
        layout = get_triangle_layout(oeis_id)
    terms = get_triangle_terms(oeis_id)
    if terms and min(terms) != layout.offset:
        raise ValueError(
            f"The b-file of {_normalize_id(oeis_id)} starts at index "
            f"{min(terms)}, but the layout has offset {layout.offset}"
        )
    return layout, terms


def get_triangle(
    oeis_id: str, layout: TriangleLayout | None = None
) -> dict[int, list[int]]:
    """Group consecutive b-file terms into triangle rows.

    Parameters
    ----------
    oeis_id : str
            Triangle ID, ignoring case and outer spaces.
    layout : TriangleLayout or None
            Layout of the triangle. By default, the registered one.

    Returns
    -------
    triangle : dict[int, list[int]]
            Rows up to the first missing index, starting at the
            OEIS offset. The last row can be partial.

    Raises
    ------
    ValueError
            If the ID is invalid, the triangle is not registered and
            has no `layout`, or the b-file starts at another offset.
    """
    layout, terms = _resolve(oeis_id, layout)
    indices = takewhile(terms.__contains__, count(layout.offset))
    return make_triangle(
        map(terms.__getitem__, indices), layout.row_length, layout.row_start
    )


def get_triangle_diagonal(
    oeis_id: str, diagonal_index: int, layout: TriangleLayout | None = None
) -> dict[int, int]:
    """Select a diagonal from the triangle's known rows.

    Parameters
    ----------
    oeis_id : str
            Triangle ID, ignoring case and outer spaces.
    diagonal_index : int
            Distance from the end of a complete row, starting at 1.
    layout : TriangleLayout or None
            Layout of the triangle. By default, the registered one.

    Returns
    -------
    diagonal : dict[int, int]
            Known cells by row, including the last partial row
            when it contains the selected cell.

    Raises
    ------
    ValueError
            As in `get_triangle`.
    """
    if layout is None:
        layout = get_triangle_layout(oeis_id)
    return make_lookup_diagonal(
        get_triangle(oeis_id, layout), diagonal_index, layout.row_length
    )


def _iterate_coordinates(layout: TriangleLayout) -> Iterator[tuple[int, int]]:
    """Yield `(n, k)` in row order, up to the first empty row."""
    for row in count(layout.row_start):
        length = layout.row_length(row)
        if length < 1:
            return
        for column in range(length):
            yield row, layout.column_start + column


def get_triangle_cells(
    oeis_id: str, layout: TriangleLayout | None = None
) -> dict[tuple[int, int], int]:
    """Index known b-file terms by row and column.

    Parameters
    ----------
    oeis_id : str
            Triangle ID, ignoring case and outer spaces.
    layout : TriangleLayout or None
            Layout of the triangle. By default, the registered one.

    Returns
    -------
    cells : dict[tuple[int, int], int]
            Known values keyed by the OEIS coordinates `(n, k)`.
            Gaps in the b-file leave the other keys unchanged.

    Raises
    ------
    ValueError
            As in `get_triangle`.
    """
    layout, terms = _resolve(oeis_id, layout)
    if not terms:
        return {}
    indices = range(layout.offset, max(terms) + 1)
    return {
        cell: terms[index]
        for index, cell in zip(
            indices, _iterate_coordinates(layout), strict=False
        )
        if index in terms
    }


TRIANGLE_LAYOUTS: Mapping[str, TriangleLayout] = MappingProxyType(
    {
        "A001263": TriangleLayout(1, _length_n, 1, 1),
        "A008828": TriangleLayout(1, _length_n, 1, 1),
        "A053121": TriangleLayout(0, _length_n_plus_1, 0, 0),
        "A060972": TriangleLayout(1, _length_n, 1, 1),
        "A078099": TriangleLayout(1, _length_n, 1, 1),
        "A259689": TriangleLayout(2, _length_half_down, 2, 2),
        "A259698": TriangleLayout(2, _length_n_minus_1, 2, 1),
        "A259701": TriangleLayout(2, _length_n_minus_1, 2, 1),
        "A259703": TriangleLayout(2, _length_n_minus_1, 2, 1),
        "A259974": TriangleLayout(1, _length_half_up, 1, 1),
        "A287548": TriangleLayout(1, _length_n, 1, 1),
        "A331499": TriangleLayout(1, _length_n, 1, 1),
        "A339179": TriangleLayout(2, _length_half_down, 2, 2),
        "A380367": TriangleLayout(0, _length_n_plus_1, 0, 0),
        "A380369": TriangleLayout(0, _length_n_plus_1, 0, 0),
        "A400429": TriangleLayout(2, _length_half_down, 2, 1),
    }
)
"""Registered triangles: offset, row length, first row and column."""
