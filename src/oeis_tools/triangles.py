"""Read OEIS b-files by row, diagonal, or cell.

(AI generated docstring)

The first lookup downloads the b-file. Later lookups reuse its terms.

Contents
--------
Functions
        get_metadata_triangle
                Get a triangle's layout and indexed b-file terms.
        get_triangle
                Group consecutive b-file terms into triangle rows.
        get_triangle_cells
                Index known b-file terms by row and column.
        get_triangle_diagonal
                Select a diagonal from the triangle's known rows.
        make_lookup_diagonal
                Select diagonal cells using complete row lengths.
        make_triangle
                Group integers into numbered rows.
"""

from __future__ import annotations

from functools import partial
from itertools import chain, count, islice, repeat, takewhile, tee
from operator import add
from typing import TYPE_CHECKING, TypedDict

from oeis_tools import BFile

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence


class TriangleMetadata(TypedDict):
    """Describe the row layout and indexed terms of a b-file.

    (AI generated docstring)
    """

    offset: int
    values_known: dict[int, int]
    row_length: Callable[[int], int]
    row_start: int
    column_start: int


def _half_rounded_up(n_row: int) -> int:
    return (n_row + 1) // 2


def make_triangle(
    box_of_integers: Iterable[int],
    row_length: Callable[[int], int],
    row_start: int,
) -> dict[int, list[int]]:
    """Group integers into numbered rows.

    (AI generated docstring)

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

    (AI generated docstring)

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


def _make_coordinates_row(
    metadata: TriangleMetadata, row: int
) -> Iterator[tuple[int, int]]:
    return zip(
        repeat(row),
        range(
            metadata["column_start"],
            metadata["column_start"] + metadata["row_length"](row),
        ),
    )


def get_metadata_triangle(oeis_id: str) -> TriangleMetadata:
    """Get a triangle's layout and indexed b-file terms.

    (AI generated docstring)

    Parameters
    ----------
    oeis_id : str
            Registered triangle ID, ignoring case and outer spaces.

    Returns
    -------
    metadata : TriangleMetadata
            Shared layout and terms. If the download fails, the
            terms stay empty and the next lookup tries again.
    """
    metadata = dictionary_triangle[str(oeis_id).upper().strip()]
    if not metadata["values_known"]:
        b_file = BFile(str(oeis_id).upper().strip())
        if b_file.indices is not None and b_file.data is not None:
            metadata["values_known"].update(
                zip(b_file.indices, b_file.data, strict=True)
            )
    return metadata


def get_triangle(oeis_id: str) -> dict[int, list[int]]:
    """Group consecutive b-file terms into triangle rows.

    (AI generated docstring)

    Parameters
    ----------
    oeis_id : str
            Registered triangle ID.

    Returns
    -------
    triangle : dict[int, list[int]]
            Rows up to the first missing index, starting at the
            OEIS offset. The last row can be partial.
    """
    metadata: TriangleMetadata = get_metadata_triangle(oeis_id)
    indices: Iterator[int] = takewhile(
        metadata["values_known"].__contains__, count(metadata["offset"])
    )
    return make_triangle(
        map(metadata["values_known"].__getitem__, indices),
        metadata["row_length"],
        metadata["row_start"],
    )


def get_triangle_diagonal(oeis_id: str, diagonal_index: int) -> dict[int, int]:
    """Select a diagonal from the triangle's known rows.

    (AI generated docstring)

    Parameters
    ----------
    oeis_id : str
            Registered triangle ID.
    diagonal_index : int
            Distance from the end of a complete row, starting at 1.

    Returns
    -------
    diagonal : dict[int, int]
            Known cells by row, including the last partial row
            when it contains the selected cell.
    """
    return make_lookup_diagonal(
        get_triangle(oeis_id),
        diagonal_index,
        dictionary_triangle[str(oeis_id).upper().strip()]["row_length"],
    )


def get_triangle_cells(oeis_id: str) -> dict[tuple[int, int], int]:
    """Index known b-file terms by row and column.

    (AI generated docstring)

    Parameters
    ----------
    oeis_id : str
            Registered triangle ID.

    Returns
    -------
    cells : dict[tuple[int, int], int]
            Known values keyed by the OEIS coordinates `(n, k)`.
            Gaps in the b-file leave the other keys unchanged.
    """
    metadata: TriangleMetadata = get_metadata_triangle(oeis_id)
    lookup_coordinates: dict[int, tuple[int, int]] = dict(
        zip(
            count(metadata["offset"]),
            islice(
                chain.from_iterable(
                    map(
                        partial(_make_coordinates_row, metadata),
                        count(metadata["row_start"]),
                    )
                ),
                max(metadata["values_known"], default=metadata["offset"] - 1)
                + 1
                - metadata["offset"],
            ),
        )
    )
    return dict(
        zip(
            map(lookup_coordinates.__getitem__, metadata["values_known"]),
            metadata["values_known"].values(),
            strict=True,
        )
    )


dictionary_triangle: dict[str, TriangleMetadata] = {
    "A001263": TriangleMetadata(
        offset=1, values_known={}, row_length=int, row_start=1, column_start=1
    ),
    "A008828": TriangleMetadata(
        offset=1, values_known={}, row_length=int, row_start=1, column_start=1
    ),
    "A053121": TriangleMetadata(
        offset=0,
        values_known={},
        row_length=partial(add, 1),
        row_start=0,
        column_start=0,
    ),
    "A060972": TriangleMetadata(
        offset=1, values_known={}, row_length=int, row_start=1, column_start=1
    ),
    "A078099": TriangleMetadata(
        offset=1, values_known={}, row_length=int, row_start=1, column_start=1
    ),
    "A259689": TriangleMetadata(
        offset=2,
        values_known={},
        row_length=lambda n_row: n_row // 2,
        row_start=2,
        column_start=2,
    ),
    "A259698": TriangleMetadata(
        offset=2,
        values_known={},
        row_length=partial(add, -1),
        row_start=2,
        column_start=1,
    ),
    "A259701": TriangleMetadata(
        offset=2,
        values_known={},
        row_length=partial(add, -1),
        row_start=2,
        column_start=1,
    ),
    "A259703": TriangleMetadata(
        offset=2,
        values_known={},
        row_length=partial(add, -1),
        row_start=2,
        column_start=1,
    ),
    "A259974": TriangleMetadata(
        offset=1,
        values_known={},
        row_length=_half_rounded_up,
        row_start=1,
        column_start=1,
    ),
    "A287548": TriangleMetadata(
        offset=1, values_known={}, row_length=int, row_start=1, column_start=1
    ),
    "A331499": TriangleMetadata(
        offset=1, values_known={}, row_length=int, row_start=1, column_start=1
    ),
    "A339179": TriangleMetadata(
        offset=2,
        values_known={},
        row_length=lambda n_row: n_row // 2,
        row_start=2,
        column_start=2,
    ),
    "A380367": TriangleMetadata(
        offset=0,
        values_known={},
        row_length=partial(add, 1),
        row_start=0,
        column_start=0,
    ),
    "A380369": TriangleMetadata(
        offset=0,
        values_known={},
        row_length=partial(add, 1),
        row_start=0,
        column_start=0,
    ),
    "A400429": TriangleMetadata(
        offset=2,
        values_known={},
        row_length=lambda n_row: n_row // 2,
        row_start=2,
        column_start=1,
    ),
}
