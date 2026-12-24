# oeis-tools

[![PyPI](https://img.shields.io/pypi/v/oeis-tools?label=PyPI)](https://pypi.org/project/oeis-tools/)
[![CI](https://github.com/MathOpenTools/oeis-tools/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/MathOpenTools/oeis-tools/actions/workflows/tests.yml?query=branch%3Amain)
[![Python](https://img.shields.io/pypi/pyversions/oeis-tools)](https://pypi.org/project/oeis-tools/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/MathOpenTools/oeis-tools/blob/main/LICENSE)
[![Documentation](https://img.shields.io/badge/docs-MkDocs-blue)](https://mathopentools.github.io/oeis-tools/)

A focused Python toolkit for working with [OEIS](https://oeis.org) integer sequences: fetch metadata, parse b-files, plot sequence values, and generate citations.

**Full documentation:** <https://mathopentools.github.io/oeis-tools/>

## Table of Contents

- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Plotting Examples](#plotting-examples)
- [API Summary](#api-summary)
- [Error Behavior](#error-behavior)
- [Development](#development)
- [Publishing](#publishing)
- [License](#license)

## Features

- Validate OEIS IDs like `A000045` and build canonical OEIS URLs / b-file names
- Fetch full sequence metadata via `Sequence` (name, authors, comments, formulas, keywords, cross-references, ...)
- Search the OEIS by text, keyword, author or terms with `oeis_search`
- Look up OEIS keyword descriptions (e.g. what `nonn` or `easy` mean)
- Extract cross-referenced OEIS IDs from a sequence's `xref` field
- Generate a ready-to-use BibTeX citation for any sequence
- Download the OEIS-hosted graph image, or display it inline in Jupyter
- Fetch and parse b-file numeric data via `BFile`
- Plot b-file values with line, joined, or scatter styles (large-integer safe)
- Read triangular sequences by row, diagonal or cell with `oeis_tools.triangles`
- Create your own b-file from a list of computed values with `create_bfile`

## Requirements

- Python 3.10+
- `requests` (installed automatically)
- Optional: `matplotlib` for plotting (`pip install "oeis-tools[plot]"`)

## Installation

```bash
pip install oeis-tools
```

With optional plotting support:

```bash
pip install "oeis-tools[plot]"
```

For local development:

```bash
git clone https://github.com/MathOpenTools/oeis-tools.git
cd oeis-tools
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,plot,docs]"
```

## Quick Start

### Utility Functions

```python
import oeis_tools as ot

ot.check_id("A000045")                # True
ot.oeis_bfile("A000045")              # 'b000045.txt'
ot.oeis_url("A000045")                # 'https://oeis.org/A000045'
ot.oeis_url("A000045", fmt="json")    # 'https://oeis.org/search?q=id:A000045&fmt=json'
ot.oeis_keyword_description("nonn")   # 'Displayed terms are nonnegative ...'
ot.extract_oeis_ids("Cf. A000032.")   # ['A000032']
ot.oeis_available()                   # True if the OEIS answers
ot.oeis_total_sequences()             # 403089 on 23 December 2026
```

### Sequence API

`Sequence` fetches a sequence's full JSON record from OEIS and exposes it as
plain attributes, plus a few convenience methods.

```python
from oeis_tools import Sequence

seq = Sequence("A000045")

seq.id            # 'A000045'
seq.name          # 'Fibonacci numbers: F(n) = F(n-1) + F(n-2) with ...'
seq.data          # [0, 1, 1, 2, 3, 5, ...]
seq.author        # ['N. J. A. Sloane']
seq.keyword       # ['nonn', 'core', 'nice', 'easy', ...]
seq.offset        # [0, 4]: first index; position of the first term above 1
seq.comment       # comments, joined with newlines
seq.formula       # formulas, joined with newlines
seq.xref          # cross-reference text
seq.ext           # extensions: credits for new terms, corrections...
seq.link          # parsed links as Markdown-style text
seq.created       # datetime | None
seq.time          # datetime | None, last modification
seq.bfile         # BFile, downloaded the first time it is used

# Convenience methods
seq.get_data_values()             # [0, 1, 1, 2, 3, 5, ...] (re-parsed as ints)
seq.get_xref_ids()                # ['A001622', 'A039834', ...]
seq.get_adjacent_ids()            # ['A000042', ..., 'A000048']
seq.get_context_ids()             # "Sequence in context" of its web page
seq.to_dict()                     # main fields, for a table
seq.get_keyword_description("nonn")
seq.get_bfile_info()              # dict: availability + basic stats
seq.get_bibtex()                  # BibTeX @misc citation, see below
seq.get_graph_png()               # raw PNG bytes of the OEIS graph
seq.get_graph_image()             # IPython.display.Image in notebooks, else bytes
```

### Searching

`oeis_search` takes a text in the OEIS search syntax or a list of terms, and
returns complete `Sequence` objects:

```python
from oeis_tools import oeis_search

oeis_search([1, 2, 5, 14, 42])[0].id  # 'A000108', the Catalan numbers

for seq in oeis_search("keyword:core fibonacci", limit=5, sort="number"):
    print(seq.id, seq.name)
```

### Citing a Sequence

`get_bibtex()` builds a ready-to-paste BibTeX entry, including authors, the
creation date (year/month/day, when known), the title prefixed with the OEIS
ID, and the entry's URL:

```python
print(seq.get_bibtex())
```

```bibtex
@misc{A000045,
  author       = {N. J. A. Sloane},
  title        = {A000045: Fibonacci numbers: F(n) = F(n-1) + F(n-2) with F(0) = 0 and F(1) = 1.},
  howpublished = {The {O}n-{L}ine {E}ncyclopedia of {I}nteger {S}equences},
  year         = {1991},
  month        = apr,
  day          = {30},
  date         = {1991-04-30},
  url          = {https://oeis.org/A000045}
}
```

### B-file API

```python
from oeis_tools import BFile

bfile = BFile("A000045")

bfile.get_filename()      # 'b000045.txt'
bfile.get_url()           # 'https://oeis.org/A000045/b000045.txt'
bfile.get_bfile_data()    # list[int] | None
bfile.get_bfile_indices() # list[int] | None, the b-file's first column
bfile.error               # None, or why there is no data

bfile.plot_data(50, show=False)                         # first 50 points
bfile.plot_data(50, show=False, plot_style="scatter")    # scatter plot
bfile.plot_data(50, show=False, plot_style="joined")     # joined/line plot
ax = bfile.plot_data(show=False, return_ax=True)         # matplotlib Axes
```

### Triangles

Read the b-file of a triangular sequence by row, diagonal or cell. Common
layouts are registered; describe any other with a `TriangleLayout`:

```python
from oeis_tools.triangles import TriangleLayout, get_triangle

get_triangle("A001263")[4]          # [1, 6, 6, 1], Narayana numbers

pascal = TriangleLayout(
    offset=0, row_length=lambda n: n + 1, row_start=0, column_start=0
)
get_triangle("A007318", pascal)[4]  # [1, 4, 6, 4, 1]
```

See the [usage guide](https://mathopentools.github.io/oeis-tools/usage/#reading-triangles)
for diagonals, cells and incomplete b-files.

### Creating a B-file

If you compute your own sequence, write it out in the standard OEIS b-file
format (`n a(n)`, one pair per line):

```python
from oeis_tools.bfile import create_bfile

my_sequence = [1, 2, 3, 5, 8, 13]
create_bfile("A213676", my_sequence, offset=1)  # writes b213676.txt
```

## Plotting Examples

Overlay two sequences on one plot:

```python
import matplotlib.pyplot as plt
from oeis_tools import BFile

N_POINTS = 200

bfile = BFile("A114906")
bfile2 = BFile("A114904")
fig, ax = plt.subplots()
bfile.plot_data(n=N_POINTS, ax=ax, show=False, color="red")
bfile2.plot_data(n=N_POINTS, ax=ax, show=True, color="blue")
plt.show()
```

Scatter versus joined:

```python
import matplotlib.pyplot as plt
from oeis_tools import BFile

bfile = BFile("A000045")
fig, ax = plt.subplots()
bfile.plot_data(80, ax=ax, show=False, plot_style="scatter", color="black")
bfile.plot_data(80, ax=ax, show=False, plot_style="joined", color="orange")
plt.show()
```

![Scatter and joined plot of the first 80 Fibonacci numbers (A000045)](https://raw.githubusercontent.com/MathOpenTools/oeis-tools/main/docs/images/scatter_vs_joined.png)

## API Summary

**Module-level utilities** (`oeis_tools`)

- `check_id(oeis_id: str) -> bool`
- `extract_oeis_ids(text: str | Iterable[str] | None) -> list[str]`
- `oeis_available(timeout=5) -> bool`
- `oeis_bfile(oeis_id: str) -> str`
- `oeis_url(oeis_id: str, fmt: str | None = None) -> str`
- `oeis_keyword_description(keyword_tag: str | None) -> str | None`
- `oeis_total_sequences(timeout=10) -> int`
- `oeis_search(query, *, limit=10, sort="relevance", timeout=10) -> list[Sequence]`

**`Sequence(oeis_id: str)`**

- `Sequence.from_record(record: dict) -> Sequence`
- `.bfile: BFile`
- `.get_data_values() -> list[int]`
- `.get_xref_ids() -> list[str]`
- `.get_adjacent_ids(n=3) -> list[str]`
- `.get_context_ids(*, timeout=10) -> list[str]`
- `.to_dict() -> dict`
- `.get_keyword_description(keyword_tag: str) -> str | None`
- `.get_bfile_info() -> dict`
- `.get_bibtex() -> str`
- `.get_graph_png(*, timeout=10, use_cache=True) -> bytes`
- `.get_graph_image(*, width=None, height=None, timeout=10, use_cache=True) -> IPython.display.Image | bytes`

**`BFile(oeis_id: str)`**

- `.error: Exception | None`
- `.get_filename() -> str`
- `.get_url() -> str`
- `.get_bfile_data() -> list[int] | None`
- `.get_bfile_indices() -> list[int] | None`
- `.plot_data(n=None, show=True, ax=None, return_ax=False, plot_style="line", **plot_kwargs) -> matplotlib.axes.Axes | None`

**`create_bfile(oeis_id: str, data: list[int], offset: int = 1, output_path: str | None = None) -> str`**
(module: `oeis_tools.bfile`)

**Triangles** (module: `oeis_tools.triangles`)

- `TriangleLayout(offset, row_length, row_start, column_start)`
- `get_triangle(oeis_id, layout=None) -> dict[int, list[int]]`
- `get_triangle_diagonal(oeis_id, diagonal_index, layout=None) -> dict[int, int]`
- `get_triangle_cells(oeis_id, layout=None) -> dict[tuple[int, int], int]`
- `get_triangle_layout(oeis_id) -> TriangleLayout`
- `get_triangle_terms(oeis_id) -> Mapping[int, int]`
- `clear_triangle_cache() -> None`

**Triangle indices** (module: `oeis_tools.triangle_index`)

- `locate_index(index, row_length, row_start, offset) -> tuple[int, int]`
- `locate_row(n, row_length, row_start, offset) -> range`
- `flatten_triangle(triangle, row_length, row_start, offset) -> dict[int, int]`

## Error Behavior

- `Sequence(...)` raises `ValueError` for invalid OEIS IDs and for IDs without an entry.
- `oeis_search(...)` returns an empty list when nothing matches. It raises `ValueError`
  for an invalid argument or too many results, and propagates HTTP errors.
- `Sequence(...)` propagates HTTP errors from the OEIS JSON endpoint.
- `Sequence.get_graph_png()` / `.get_graph_image()` propagate HTTP errors from OEIS.
- `BFile.get_bfile_data()` returns `None` when a b-file cannot be fetched or parsed.
  `BFile.error` then says why: a `requests.RequestException` if the download failed,
  or a `ValueError` if the file is malformed or has no terms.
- The triangle functions raise `ValueError` for an unregistered triangle without a
  layout, or a layout with the wrong offset. They return an empty result when the
  b-file cannot be fetched.
- `BFile.plot_data(...)` raises `ValueError` when no b-file data is available, and
  `ImportError` when `matplotlib` is not installed.

## Development

Set up the environment (see [Installation](#installation) above), then:

```bash
# Run the test suite (coverage is enabled via pyproject.toml)
pytest -q

# Format and lint
ruff format .
ruff check . --fix

# Build and verify distributions
python -m build
python -m twine check dist/*
```

Optionally install the pre-commit hooks (whitespace/YAML/TOML checks, ruff)
so they run automatically on every commit:

```bash
pre-commit install
```

Contribution guide: see [`CONTRIBUTING.md`](https://github.com/MathOpenTools/oeis-tools/blob/main/CONTRIBUTING.md).

## Publishing

This repository includes a GitHub Actions publish workflow at
[`.github/workflows/publish.yml`](https://github.com/MathOpenTools/oeis-tools/blob/main/.github/workflows/publish.yml).

- Automatic publish trigger: GitHub Release `published`
- Manual publish trigger: `workflow_dispatch`
- Upload target: PyPI via trusted publishing (`id-token`)

## License

MIT. See [`LICENSE`](https://github.com/MathOpenTools/oeis-tools/blob/main/LICENSE).
