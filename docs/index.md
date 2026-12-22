# oeis-tools

A focused Python toolkit for working with OEIS integer sequences: fetch metadata, search, parse b-files, read triangles, and plot sequence values.

## Overview

Welcome to the `oeis-tools` documentation. This library allows you to interact with the Online Encyclopedia of Integer Sequences (OEIS) programmatically.

- **Fast & Lightweight:** Fetch sequence metadata and data without bloat.
- **Search:** Find sequences by text, keyword, author or terms.
- **B-files:** Read their terms as Python integers of any size, or write your own.
- **Plotting:** Built-in `matplotlib` integration for visualizing sequence data.
- **Triangles:** Read triangular sequences by row, diagonal or cell.

## Quick Start

```bash
pip install oeis-tools
```

For plotting, install it with `matplotlib`: `pip install "oeis-tools[plot]"`.

```python
import oeis_tools as ot

seq = ot.Sequence("A000045")
print(seq.name)  # Fibonacci numbers: F(n) = F(n-1) + F(n-2) with ...
```

Check out the [Usage Guide](usage.md) for examples, and the [API Reference](reference/sequence.md) to see all the available classes and functions.
