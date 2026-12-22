# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero

"""Search the OEIS by text, keyword, author or terms."""

from __future__ import annotations

from operator import index
from typing import TYPE_CHECKING

import requests

from .sequence import Sequence
from .utils import OEIS_URL

if TYPE_CHECKING:
    from collections.abc import Iterable

# Without an account, the OEIS shows only the first 100 results.
MAX_RESULTS = 100
SORT_ORDERS = ("relevance", "references", "number", "modified", "created")


def _format_query(query: str | Iterable[int]) -> str:
    """Return the query as text, with integer terms joined by commas."""
    if isinstance(query, str):
        text = query.strip()
    else:
        text = ",".join(str(index(term)) for term in query)
    if not text:
        raise ValueError("The search query is empty")
    return text


def _get(params: dict[str, str | int], timeout: int | float):
    """Request the OEIS search page and check the HTTP status."""
    response = requests.get(
        f"{OEIS_URL}/search", params=params, timeout=timeout
    )
    response.raise_for_status()
    return response


def oeis_search(
    query: str | Iterable[int],
    *,
    limit: int = 10,
    sort: str = "relevance",
    timeout: int | float = 10,
) -> list[Sequence]:
    """
    Search the OEIS and return the matching sequences.

    The results come complete from a single request: reading their
    attributes needs no other one, except for the b-file and the graph.

    Parameters
    ----------
    query : str or Iterable[int]
        Text in the OEIS search syntax, such as
        ``"keyword:core fibonacci"``, or consecutive terms, such as
        ``[1, 2, 5, 14, 42]``.
    limit : int
        Maximum number of results, from 1 to 100. The OEIS shows no
        more without an account.
    sort : str
        Order of the results: ``"relevance"``, ``"references"``,
        ``"number"``, ``"modified"`` or ``"created"``.
    timeout : int or float
        Timeout in seconds for each HTTP request.

    Returns
    -------
    list[Sequence]
        Matching sequences, or an empty list if there are none.

    Raises
    ------
    ValueError
        If the query is empty, ``limit`` or ``sort`` is not valid, or
        the OEIS finds too many results to show any.
    requests.RequestException
        If the request fails.
    """
    text = _format_query(query)
    if not 1 <= index(limit) <= MAX_RESULTS:
        raise ValueError(f"limit must be from 1 to {MAX_RESULTS}: {limit}")
    if sort not in SORT_ORDERS:
        raise ValueError(
            f"sort must be one of {', '.join(SORT_ORDERS)}: {sort!r}"
        )

    params = {"q": text, "n": index(limit), "sort": sort, "fmt": "json"}
    records = _get(params, timeout).json()
    if records:
        return [Sequence.from_record(record) for record in records[:limit]]

    # The JSON is null both for no results and for too many; only the
    # text format tells them apart.
    answer = _get({"q": text, "fmt": "text"}, timeout).text
    if "Too many results" in answer:
        raise ValueError(f"Too many results; narrow the search: {text!r}")
    return []
