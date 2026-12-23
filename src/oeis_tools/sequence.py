# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2025 Enrique Pérez Herrero

"""Tools and utilities for working with OEIS integer sequences."""

from __future__ import annotations

import re
from datetime import datetime
from functools import cached_property
from operator import index
from typing import Any

import requests

from .bfile import BFile
from .utils import (
    OEIS_URL,
    check_id,
    extract_oeis_ids,
    oeis_keyword_description,
    oeis_url,
)

_DICT_FIELDS = (
    "id",
    "name",
    "data",
    "offset",
    "keyword",
    "author",
    "ext",
    "m_id",
    "n_id",
    "references",
    "revision",
    "created",
    "time",
)


class Sequence:
    """
    An OEIS sequence, with its data fetched from the JSON API.

    Attributes
    ----------
    id : str
        The OEIS ID.
    json : dict
        The JSON data fetched from OEIS for the sequence.
    m_id : str or None
        The M ID from the 'id' field (e.g., 'M0692'), or None.
    n_id : str or None
        The N ID from the 'id' field (e.g., 'N0256'), or None.
    time : datetime or None
        The last modification time from the 'time' field.
    created : datetime or None
        The creation time from the 'created' field.
    link : str
        Formatted links from the 'link' field as printable text
        with hyperlinks.
    bfile : BFile
        The b-file, downloaded the first time it is used.
    data : list[int]
        Parsed integer terms from the 'data' field.
    data_raw : str
        Raw sequence data string from OEIS JSON.
    name : str
        The sequence name from the 'name' field.
    comment : str
        Comments from the 'comment' field.
    reference : str
        References from the 'reference' field.
    formula : str
        Formulas from the 'formula' field.
    example : str
        Examples from the 'example' field.
    maple : str
        Maple code from the 'maple' field.
    mathematica : str
        Mathematica code from the 'mathematica' field.
    program : str
        Programs from the 'program' field.
    xref : str
        Cross-references from the 'xref' field.
    ext : str
        Extensions, such as credits for new terms or corrections, from
        the 'ext' field.
    keyword : list[str]
        Keywords parsed from the 'keyword' field.
    offset : list[int]
        Offset values parsed from the 'offset' field.
    author : list[str]
        Author names parsed from the 'author' field.
    references : str
        Additional references from the 'references' field.
    revision : str
        Revision information from the 'revision' field.
    """

    def __init__(self, oeis_id: str) -> None:
        """
        Initialize the Sequence with the given OEIS ID.

        Parameters
        ----------
        oeis_id : str
            The OEIS ID, e.g., 'A000001'.

        Raises
        ------
        ValueError
            If the oeis_id is invalid or has no OEIS entry.
        requests.HTTPError
            If the request fails.
        """
        if not check_id(oeis_id):
            raise ValueError(f"Invalid OEIS ID: {oeis_id}")

        json_url = oeis_url(oeis_id, fmt="json")
        response = requests.get(json_url, timeout=10)
        response.raise_for_status()
        records = response.json()
        if not records:
            raise ValueError(f"No OEIS entry found for {oeis_id}")
        self._load(oeis_id, records[0])

    @classmethod
    def from_record(cls, record: dict[str, Any]) -> Sequence:
        """
        Build a sequence from an OEIS JSON record, without a request.

        Parameters
        ----------
        record : dict
            One entry of an OEIS JSON response, with its ``number``.

        Returns
        -------
        Sequence
            The sequence described by the record.
        """
        sequence = cls.__new__(cls)
        sequence._load(f"A{record['number']:06d}", record)
        return sequence

    def _load(self, oeis_id: str, record: dict[str, Any]) -> None:
        """Set the attributes from an OEIS JSON record."""
        self.json = record
        self.id = oeis_id

        # Add direct attributes from json
        self.data_raw = self.json.get("data", "")
        self.data = self._parse_data_values(self.data_raw)
        self.name = self.json.get("name", "")
        comment_raw = self.json.get("comment", [])
        self.comment = (
            "\n".join(comment_raw)
            if isinstance(comment_raw, list)
            else comment_raw
        )
        reference_raw = self.json.get("reference", [])
        self.reference = (
            "\n".join(reference_raw)
            if isinstance(reference_raw, list)
            else reference_raw
        )
        formula_raw = self.json.get("formula", [])
        self.formula = (
            "\n".join(formula_raw)
            if isinstance(formula_raw, list)
            else formula_raw
        )
        example_raw = self.json.get("example", [])
        self.example = (
            "\n".join(example_raw)
            if isinstance(example_raw, list)
            else example_raw
        )
        maple_raw = self.json.get("maple", [])
        self.maple = (
            "\n".join(maple_raw) if isinstance(maple_raw, list) else maple_raw
        )
        mathematica_raw = self.json.get("mathematica", [])
        self.mathematica = (
            "\n".join(mathematica_raw)
            if isinstance(mathematica_raw, list)
            else mathematica_raw
        )
        program_raw = self.json.get("program", [])
        self.program = (
            "\n".join(program_raw)
            if isinstance(program_raw, list)
            else program_raw
        )
        xref_raw = self.json.get("xref", [])
        self.xref = (
            "\n".join(xref_raw) if isinstance(xref_raw, list) else xref_raw
        )
        ext_raw = self.json.get("ext", [])
        self.ext = "\n".join(ext_raw) if isinstance(ext_raw, list) else ext_raw
        self.keyword = self._parse_keywords(self.json.get("keyword", ""))
        self.offset = self._parse_offset(self.json.get("offset", ""))
        self.author = self._parse_authors(self.json.get("author", ""))
        references_raw = self.json.get("references", [])
        self.references = (
            "\n".join(references_raw)
            if isinstance(references_raw, list)
            else references_raw
        )
        self.revision = self.json.get("revision", "")

        # Parse M and N IDs from the 'id' field; either can be missing
        id_str = self.json.get("id", "")
        parts = id_str.split() if id_str else []
        self.m_id = next((p for p in parts if p.startswith("M")), None)
        self.n_id = next((p for p in parts if p.startswith("N")), None)

        # Parse time and created as datetime objects
        time_str = self.json.get("time")
        self.time = datetime.fromisoformat(time_str) if time_str else None
        created_str = self.json.get("created")
        self.created = (
            datetime.fromisoformat(created_str) if created_str else None
        )

        # Parse links as formatted text with hyperlinks
        links = self.json.get("link", [])
        formatted_links = []
        for link in links:
            # Parse HTML <a href="url">text</a> and convert to Markdown
            # [text](url)
            match = re.search(r'<a href="([^"]*)">(.*?)</a>', link)
            if match:
                url, text = match.groups()
                if url.startswith("/"):
                    url = OEIS_URL + url
                formatted_links.append(f"[{text}]({url})")
            else:
                # If no <a>, just add the text, but replace relative
                # URLs
                formatted_link = re.sub(r'href="/', f'href="{OEIS_URL}/', link)
                formatted_links.append(formatted_link)
        self.link = "\n".join(formatted_links) if formatted_links else ""

    @cached_property
    def bfile(self) -> BFile:
        """
        Return the b-file, downloading it the first time.

        Returns
        -------
        BFile
            The b-file of the sequence. Its ``data`` is None if it could
            not be fetched or parsed.
        """
        return BFile(self.id)

    def get_bfile_info(self) -> dict:
        """
        Return summary information about the attached b-file data.

        Returns
        -------
        dict
            Metadata and basic stats for b-file values.
        """
        data = self.bfile.get_bfile_data() if self.bfile else None
        if data is None:
            return {
                "available": False,
                "filename": self.bfile.get_filename() if self.bfile else None,
                "url": self.bfile.get_url() if self.bfile else None,
                "length": 0,
                "first": None,
                "last": None,
                "min": None,
                "max": None,
            }

        return {
            "available": True,
            "filename": self.bfile.get_filename(),
            "url": self.bfile.get_url(),
            "length": len(data),
            "first": data[0] if data else None,
            "last": data[-1] if data else None,
            "min": min(data) if data else None,
            "max": max(data) if data else None,
        }

    def get_xref_ids(self) -> list[str]:
        """
        Extract OEIS IDs from the parsed cross-reference text.

        Returns
        -------
        list[str]
            Unique OEIS IDs (e.g. ``A000045``) in first-seen order.
        """
        return extract_oeis_ids(self.xref)

    def get_adjacent_ids(self, n: int = 3) -> list[str]:
        """
        Return the IDs with the nearest A-numbers, without a request.

        Parameters
        ----------
        n : int
            Number of IDs before the sequence, and of IDs after it.

        Returns
        -------
        list[str]
            OEIS IDs in increasing order, without the sequence itself.
            None is lower than ``A000001``; the last ones may not exist
            yet.

        Raises
        ------
        ValueError
            If ``n`` is negative.
        """
        if index(n) < 0:
            raise ValueError(f"n must not be negative: {n}")
        number = int(self.id[1:])
        return [
            f"A{near:06d}"
            for near in range(max(1, number - n), number + n + 1)
            if near != number
        ]

    def get_context_ids(self, *, timeout: int | float = 10) -> list[str]:
        """
        Return the IDs that the OEIS lists as "Sequence in context".

        They are the nearest sequences in lexicographic order of their
        terms, usually three before and three after. Each call downloads
        the web page of the sequence, as the JSON API lacks them.

        Parameters
        ----------
        timeout : int or float
            Timeout in seconds for the HTTP request.

        Returns
        -------
        list[str]
            OEIS IDs in the order of the page, without the sequence
            itself.

        Raises
        ------
        requests.RequestException
            If the request fails.
        ValueError
            If the page does not have the expected line.
        """
        response = requests.get(oeis_url(self.id), timeout=timeout)
        response.raise_for_status()
        # The titles of the links can have other IDs: read only links
        line = re.search(r"Sequence in context:(.*?)</div>", response.text)
        ids = re.findall(r'href="/(A\d{6,})"', line[1]) if line else []
        if not ids:
            raise ValueError(
                f"The page of {self.id} has no 'Sequence in context' line"
            )
        return ids

    def to_dict(self) -> dict[str, Any]:
        """
        Return the main fields of the sequence as a dictionary.

        It suits a table with one row per sequence, such as
        ``pandas.DataFrame(seq.to_dict() for seq in sequences)``.

        Returns
        -------
        dict
            ``id``, ``name``, ``data``, ``offset``, ``keyword``,
            ``author``, ``ext``, ``m_id``, ``n_id``, ``references``,
            ``revision``, ``created`` and ``time``, with the same values
            as the attributes. The lists are copies.
        """
        fields = {name: getattr(self, name) for name in _DICT_FIELDS}
        return {
            name: list(value) if isinstance(value, list) else value
            for name, value in fields.items()
        }

    def get_graph_png(
        self, *, timeout: int | float = 10, use_cache: bool = True
    ) -> bytes:
        """
        Download the OEIS graph image as PNG bytes.

        Parameters
        ----------
        timeout : int or float
            Timeout in seconds for the HTTP request.
        use_cache : bool
            When True, reuse previously downloaded PNG bytes.

        Returns
        -------
        bytes
            PNG file content.

        Raises
        ------
        requests.HTTPError
            When the OEIS request fails.
        """
        if use_cache and getattr(self, "_graph_png", None) is not None:
            return self._graph_png

        url = oeis_url(self.id, fmt="graph")
        response = requests.get(url, timeout=timeout)
        response.raise_for_status()
        png_bytes = response.content
        self._graph_png = png_bytes
        return png_bytes

    def get_graph_image(
        self,
        *,
        width: int | None = None,
        height: int | None = None,
        timeout: int | float = 10,
        use_cache: bool = True,
    ) -> Any | bytes:
        """
        Retrieve the OEIS graph image for display in Jupyter.

        When IPython is available, this returns an
        ``IPython.display.Image``. Otherwise it returns the raw PNG
        bytes.

        Parameters
        ----------
        width : int or None
            Display width in pixels.
        height : int or None
            Display height in pixels.
        timeout : int or float
            Timeout in seconds for the HTTP request.
        use_cache : bool
            When True, reuse previously downloaded PNG bytes.

        Returns
        -------
        IPython.display.Image or bytes
            Display object or raw PNG bytes.
        """
        png_bytes = self.get_graph_png(timeout=timeout, use_cache=use_cache)
        try:
            from IPython.display import Image
        except ImportError:
            return png_bytes
        return Image(data=png_bytes, format="png", width=width, height=height)

    def get_data_values(self) -> list[int]:
        """
        Return the parsed sequence data terms.

        Returns
        -------
        list[int]
            Values extracted from ``self.data``.
        """
        data_raw = self.data
        if isinstance(data_raw, list):
            tokens = data_raw
        elif isinstance(data_raw, str):
            tokens = re.findall(r"[-+]?\d+", data_raw)
        else:
            return []

        values = []
        for token in tokens:
            try:
                values.append(int(token))
            except (TypeError, ValueError):
                continue
        return values

    @staticmethod
    def _parse_data_values(data_raw) -> list[int]:
        """
        Parse a raw OEIS data field into integer values.

        Parameters
        ----------
        data_raw : str or list
            Raw ``data`` value from OEIS JSON.

        Returns
        -------
        list[int]
            Parsed integer sequence terms.
        """
        if isinstance(data_raw, list):
            tokens = data_raw
        elif isinstance(data_raw, str):
            tokens = re.findall(r"[-+]?\d+", data_raw)
        else:
            return []

        values = []
        for token in tokens:
            try:
                values.append(int(token))
            except (TypeError, ValueError):
                continue
        return values

    def get_keyword_description(self, keyword_tag: str) -> str | None:
        """
        Return the OEIS keyword description for a given tag.

        Parameters
        ----------
        keyword_tag : str
            OEIS keyword tag, e.g. ``"nonn"``.

        Returns
        -------
        str or None
            Description text, or ``None`` when unknown.
        """
        return oeis_keyword_description(keyword_tag)

    def get_bibtex(self) -> str:
        """
        Build a BibTeX ``@misc`` entry citing this OEIS sequence.

        Returns
        -------
        str
            A BibTeX ``@misc`` entry including the sequence authors,
            creation date (with month and day when available), a title
            of the form ``"A000045: Fibonacci numbers"``, and the OEIS
            URL.
        """
        # Braces: "Honaker, Jr." is not "Last, First" for BibTeX
        authors = (
            " and ".join(
                f"{{{name}}}" if "," in name else name for name in self.author
            )
            if self.author
            else "OEIS Foundation Inc."
        )
        year = str(self.created.year) if self.created else ""
        date = self.created.strftime("%Y-%m-%d") if self.created else ""
        url = oeis_url(self.id)
        title = f"{self.id}: {self.name}" if self.name else self.id

        fields = [
            ("author", f"{{{authors}}}"),
            ("title", f"{{{title}}}"),
            (
                "howpublished",
                "{The {O}n-{L}ine {E}ncyclopedia of {I}nteger {S}equences}",
            ),
            ("year", f"{{{year}}}"),
        ]
        if self.created:
            fields.append(("month", self.created.strftime("%b").lower()))
            fields.append(("day", f"{{{self.created.day:02d}}}"))
        fields.append(("date", f"{{{date}}}"))
        fields.append(("url", f"{{{url}}}"))

        width = max(len(name) for name, _ in fields)
        body = ",\n".join(
            f"  {name.ljust(width)} = {value}" for name, value in fields
        )
        return f"@misc{{{self.id},\n{body}\n}}"

    @staticmethod
    def _parse_authors(author_raw) -> list[str]:
        """
        Parse OEIS author field into a clean list of author names.

        The field is free text: names, registered ones between
        underscores, joined by commas or "and", then dates and often a
        credit (``_N. J. A. Sloane_, Apr 14 2010, based on a
        communication from _Don Knuth_``). The names are read up to the
        first text that is neither a name nor a date. If it starts with
        such a text, all the registered names are returned.

        Parameters
        ----------
        author_raw : str or list[str]
            Raw author value from OEIS JSON.

        Returns
        -------
        list[str]
            Cleaned author names, without repetitions.
        """
        if isinstance(author_raw, str):
            text = author_raw
        elif isinstance(author_raw, list):
            text = ", ".join(author_raw)
        else:
            return []

        names = Sequence._leading_names(text) or re.findall(r"_([^_]+)_", text)
        return list(dict.fromkeys(names))

    @staticmethod
    def _leading_names(text: str) -> list[str]:
        """Return the names at the start of an OEIS author field."""
        names = []
        for token in re.findall(r"_[^_]+_|[^_,]+", text):
            if token.startswith("_"):
                names.append(token.strip("_ "))
                continue
            for part in re.split(r"(?:^|\s)(?:and|&)(?=\s|$)", token):
                name, bracket, _ = part.partition("(")
                name = name.strip()
                if re.search(r"\w", name) and not Sequence._is_date_token(
                    name
                ):
                    if not Sequence._is_plain_name(name):
                        return names
                    names.append(name)
                if bracket:
                    return names
        return names

    @staticmethod
    def _is_plain_name(value: str) -> bool:
        """Return True for capitalized words and particles (``de``)."""
        particles = {"de", "la", "van", "von", "der", "den", "da", "di", "du"}
        return all(
            word[0].isupper() or word in particles for word in value.split()
        )

    @staticmethod
    def _is_date_token(value: str) -> bool:
        """
        Return True when a token is a date, not an author name.

        Examples that should be filtered:
        - ``1964``
        - ``Apr 28 2012``
        - ``Apr 28`` (from ``Apr 28, 2012``)
        - ``Apr 2012``
        - ``2012-04-28``
        """
        month = r"[A-Za-z]{3,9}\.?"
        date_patterns = [
            r"\d{4}",
            rf"{month} (\d{{1,2}} )?\d{{4}}",
            rf"{month} \d{{1,2}}",
            rf"\d{{1,2}} {month} \d{{4}}",
            r"\d{4}-\d{2}-\d{2}",
        ]
        value = value.rstrip(".")
        return any(re.fullmatch(pattern, value) for pattern in date_patterns)

    @staticmethod
    def _parse_offset(offset_raw) -> list[int]:
        """
        Parse OEIS offset field into a list of integers.

        Typical OEIS values look like ``"0,2"`` and are returned as
        ``[0, 2]``.
        """
        if isinstance(offset_raw, list):
            tokens = offset_raw
        elif isinstance(offset_raw, str):
            tokens = offset_raw.split(",")
        else:
            return []

        offsets = []
        for token in tokens:
            value = str(token).strip()
            if not value:
                continue
            try:
                offsets.append(int(value))
            except ValueError:
                continue
        return offsets

    @staticmethod
    def _parse_keywords(keyword_raw) -> list[str]:
        """
        Parse OEIS keyword field into a list of strings.

        Typical OEIS values look like ``"nonn,easy"`` and are returned
        as ``["nonn", "easy"]``.
        """
        if isinstance(keyword_raw, list):
            tokens = keyword_raw
        elif isinstance(keyword_raw, str):
            tokens = keyword_raw.split(",")
        else:
            return []

        keywords = []
        for token in tokens:
            value = str(token).strip()
            if value:
                keywords.append(value)
        return keywords


__all__ = ["Sequence"]
