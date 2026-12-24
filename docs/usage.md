# Usage Guide

This guide covers the core functionalities of `oeis-tools` with practical examples.

## Retrieving Metadata

The `Sequence` class fetches the extensive metadata provided by the OEIS JSON API.

```python
from oeis_tools import Sequence

seq = Sequence("A000045")

print(f"ID: {seq.id}")
print(f"Name: {seq.name}")
print(f"Author: {seq.author}")
print(f"Keywords: {seq.keyword}")

# Get the first few terms of the sequence
print(f"Data: {seq.data[:10]}")
```

## Searching the OEIS

`oeis_search` takes a text in the
[OEIS search syntax](https://oeis.org/hints.html) or a list of consecutive
terms:

```python
from oeis_tools import oeis_search

for seq in oeis_search("keyword:core fibonacci", limit=5):
    print(seq.id, seq.name)

catalan = oeis_search([1, 2, 5, 14, 42])[0]
catalan.id  # 'A000108'
```

The results are complete `Sequence` objects, so reading their name, terms or
formulas needs no other request. Sort them with `sort`: `"relevance"` (the
default), `"references"`, `"number"`, `"modified"` or `"created"`.

- Without an account, the OEIS shows only the first 100 results, so `limit`
  goes from 1 to 100.
- If nothing matches, the list is empty.
- If too much matches, the OEIS shows nothing and `oeis_search` raises
  `ValueError`: add words or keywords to narrow the search.

The OEIS asks robots not to use its search. Please don't call `oeis_search` in
long loops.

## Related Sequences and Tables

A `Sequence` gives the IDs of other sequences related to it:

```python
seq = Sequence("A000045")

seq.get_xref_ids()      # cited in its cross-references
seq.get_adjacent_ids()  # nearest A-numbers
seq.get_context_ids()   # nearest in lexicographic order of their terms
```

Only `get_context_ids()` needs a request, to the web page of the sequence.

`to_dict()` returns the main fields. With pandas, which you must install
separately, the results of a search become a table:

```python
import pandas as pd

results = oeis_search("keyword:core fibonacci", limit=5)
table = pd.DataFrame(seq.to_dict() for seq in results)
```

## Reading B-Files

A b-file has more terms than the main entry, often thousands. `BFile`
downloads and parses it:

```python
from oeis_tools import BFile

bfile = BFile("A000045")
bfile.data[:5]     # [0, 1, 1, 2, 3]
bfile.indices[:5]  # [0, 1, 2, 3, 4]
```

A `Sequence` has its own in `seq.bfile`, downloaded the first time you use it.

If there is no data, `bfile.data` is `None` and `bfile.error` says why: a
`requests.RequestException` if the download failed, or a `ValueError` if the
file is malformed or has no terms.

To know beforehand whether the OEIS answers, call `oeis_available()`.

## Plotting Data

You can quickly plot sequence data using the built-in matplotlib integration in the `BFile` class. It needs `matplotlib`: `pip install "oeis-tools[plot]"`.

### Example: Plotting a Single Sequence

```python
from oeis_tools import BFile

# Fetch the Fibonacci sequence b-file
bfile = BFile("A000045")

# Plot the first 80 points using a scatter plot
bfile.plot_data(80, plot_style="scatter", color="black")
```

### Example: Overlaying Sequences

You can use the `ax` parameter to overlay multiple sequences on the same matplotlib axes.

```python
import matplotlib.pyplot as plt
from oeis_tools import BFile

N_POINTS = 200

bfile1 = BFile("A114906")
bfile2 = BFile("A114904")

fig, ax = plt.subplots()

# Plot first sequence in red without showing the figure yet
bfile1.plot_data(n=N_POINTS, ax=ax, show=False, color="red")

# Plot second sequence in blue and show the figure
bfile2.plot_data(n=N_POINTS, ax=ax, show=True, color="blue")
```

## Reading Triangles

The OEIS stores a triangle as a single sequence, read by rows. The
`oeis_tools.triangles` module puts the terms of its b-file back in rows.

### Registered Triangles

The triangles in `TRIANGLE_LAYOUTS` need only their OEIS ID. For example,
A001263 is the triangle of Narayana numbers:

```python
from oeis_tools.triangles import (
    get_triangle,
    get_triangle_cells,
    get_triangle_diagonal,
)

rows = get_triangle("A001263")
rows[4]  # [1, 6, 6, 1]

# Diagonals count from the end of each row, starting at 1
diagonal = get_triangle_diagonal("A001263", 2)
diagonal[4]  # 6

# Cells use the row and column numbers of the OEIS entry
cells = get_triangle_cells("A001263")
cells[4, 2]  # 6
```

The three functions return dictionaries: rows and diagonals are keyed by row
number, and cells by `(row, column)`.

### Any Other Triangle

Describe the triangle with a `TriangleLayout` and pass it to the same
functions. Pascal's triangle (A007318) starts at index 0, row 0 and column 0,
and row `n` has `n + 1` cells:

```python
from oeis_tools.triangles import TriangleLayout, get_triangle

pascal = TriangleLayout(
    offset=0,
    row_length=lambda n: n + 1,
    row_start=0,
    column_start=0,
)

get_triangle("A007318", pascal)[4]  # [1, 4, 6, 4, 1]
```

The offset must be the first index of the b-file; otherwise the functions
raise `ValueError`.

### Incomplete Data

- The last row can be partial if the b-file ends in the middle of it.
- If the b-file skips an index, `get_triangle` stops there, while
  `get_triangle_cells` keeps the cells after the gap.
- If the download fails, the result is empty, and the next call tries again.

Each b-file is downloaded once and its terms are reused. Call
`clear_triangle_cache()` to download them again.

### From Cells to B-File Indices and Back

The `oeis_tools.triangle_index` module needs only the layout of the rows and
downloads nothing. In Pascal's triangle, with `pascal` as above:

```python
from oeis_tools.triangle_index import (
    flatten_triangle,
    locate_index,
    locate_row,
)

where = (pascal.row_length, pascal.row_start, pascal.offset)

locate_index(12, *where)  # (4, 2): row 4, third cell
locate_row(4, *where)     # range(10, 15)
locate_row(4, *where)[2]  # 12

# The terms by index, with a gap for the missing row 1
flatten_triangle({0: [1], 2: [1, 2, 1]}, *where)
# {0: 1, 3: 1, 4: 2, 5: 1}
```

Columns are counted from 0; add `column_start` to get the column of the OEIS.
A row or an index before the first one raises `ValueError`.

## Creating Custom B-Files

If you generate an OEIS sequence locally, you can create a compliant b-file using `create_bfile`.

```python
from oeis_tools.bfile import create_bfile

my_sequence = [1, 2, 3, 5, 8, 13]
# Generates b213676.txt in the current directory starting from n=1
create_bfile("A213676", my_sequence, offset=1)
```
