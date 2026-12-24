# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Hunter Hogan

"""Convert between the cells of a triangle and b-file indices.

The b-file of a triangle has one flat sequence: the rows, one after
another. These functions need only the layout of the rows. They do not
download anything.

Columns are counted from zero. To get the column of the OEIS, as in
`get_triangle_cells`, add the `column_start` of the `TriangleLayout`.
"""

from __future__ import annotations

from itertools import accumulate, count, takewhile
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence


def _check_row(n: int, row_start: int) -> None:
    """Raise ValueError if row `n` is before the first one."""
    if n < row_start:
        raise ValueError(f"Row {n} is before the first row, {row_start}")


def flatten_triangle(
    triangle: Mapping[int, Sequence[int]],
    row_length: Callable[[int], int],
    row_start: int,
    offset: int,
) -> dict[int, int]:
    """Key the supplied triangle cells by their flat indices.

    Missing rows and missing cells at the end of a partial row leave
    gaps in the flat indices. Each row occupies the space prescribed by
    `row_length`, regardless of the available values.

    Parameters
    ----------
    triangle : Mapping[int, Sequence[int]]
        Row numbers mapped to cell sequences beginning at column zero.
        Rows can be partial or absent; supplied row numbers must be at
        least `row_start`.
    row_length : Callable[[int], int]
        Nonnegative number of cells in each complete row.
    row_start : int
        Number of the first row represented by the flat sequence.
    offset : int
        Flat index of the first cell of row `row_start`.

    Returns
    -------
    sequence : dict[int, int]
        Supplied values keyed by flat index, in supplied row and cell
        order. Values beyond the complete length of a row are omitted.

    Raises
    ------
    ValueError
        If a row is before `row_start`.

    See Also
    --------
    `make_triangle`
        Group consecutive flat values into rows.
    `locate_row`
        Obtain the flat-index range of a complete row.
    """
    if not triangle:
        return {}
    _check_row(min(triangle), row_start)
    row_starts = tuple(
        accumulate(
            map(row_length, range(row_start, max(triangle))), initial=offset
        )
    )
    sequence: dict[int, int] = {}
    for n, cells in triangle.items():
        first = row_starts[n - row_start]
        indices = range(first, first + row_length(n))
        sequence.update(zip(indices, cells, strict=False))
    return sequence


def locate_index(
    index: int, row_length: Callable[[int], int], row_start: int, offset: int
) -> tuple[int, int]:
    """Locate the row and zero-based column of a flat index.

    Row boundaries depend on complete row lengths, so the corresponding
    cell values need not be available.

    Parameters
    ----------
    index : int
        Flat index of a cell, at least `offset`.
    row_length : Callable[[int], int]
        Nonnegative number of cells in each complete row. Starting at
        `offset`, cumulative row lengths must eventually exceed `index`.
    row_start : int
        Number of the first row represented by the flat sequence.
    offset : int
        Flat index of the first cell of row `row_start`.

    Returns
    -------
    row_and_column : tuple[int, int]
        Row number and zero-based column of the cell at `index`.

    Raises
    ------
    ValueError
        If `index` is less than `offset`.

    See Also
    --------
    `locate_row`
        Obtain a row's flat-index range, indexed by zero-based column.
    """
    if index < offset:
        raise ValueError(f"Index {index} is before the first one, {offset}")
    box_of_indices_first: tuple[int, ...] = tuple(
        takewhile(
            index.__ge__,
            accumulate(map(row_length, count(row_start)), initial=offset),
        )
    )
    return (
        row_start + len(box_of_indices_first) - 1,
        index - box_of_indices_first[-1],
    )


def locate_row(
    n: int, row_length: Callable[[int], int], row_start: int, offset: int
) -> range:
    """Locate the flat-index range of a complete triangle row.

    The range includes every cell of row `n`, regardless of which cell
    values are available. Indexing the range by a zero-based column
    gives that cell's flat index.

    Parameters
    ----------
    n : int
        Row number, at least `row_start`.
    row_length : Callable[[int], int]
        Nonnegative number of cells in each complete row from
        `row_start` through `n`.
    row_start : int
        Number of the first row represented by the flat sequence.
    offset : int
        Flat index of the first cell of row `row_start`.

    Returns
    -------
    indices : range
        Consecutive flat indices of row `n`, with `row_length(n)`
        entries.

    Raises
    ------
    ValueError
        If `n` is less than `row_start`.

    See Also
    --------
    `locate_index`
        Obtain the row and zero-based column of a flat index.
    """
    _check_row(n, row_start)
    index_first: int = offset + sum(map(row_length, range(row_start, n)))
    return range(index_first, index_first + row_length(n))
