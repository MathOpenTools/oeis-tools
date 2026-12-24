# Changelog

All notable changes to oeis-tools are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- `Makefile` with the common tasks (`make help`): `setup`, `lint`, `test`,
  `check`, `docs`, `build`, `version`…
- `oeis_search` searches the OEIS by text or by terms and returns up to
  100 complete `Sequence` objects from a single request.
- `Sequence.from_record` builds a sequence from an OEIS JSON record.
- `oeis_available` tells whether the OEIS can be reached, and
  `extract_oeis_ids` finds the OEIS IDs in a text, as in the R package.
- `Sequence` has the extensions of the entry in `ext`, and three methods:
  `get_adjacent_ids()`, `get_context_ids()` (the "Sequence in context" of
  its web page) and `to_dict()`, with its main fields.
- `oeis_total_sequences` returns the number of sequences in the OEIS.
- `oeis_tools.triangles` reads the b-file of a triangular sequence by
  row (`get_triangle`), diagonal (`get_triangle_diagonal`) or cell
  (`get_triangle_cells`). 16 triangles are registered in
  `TRIANGLE_LAYOUTS`; any other can be read by passing its
  `TriangleLayout`. Downloaded terms are reused until
  `clear_triangle_cache` is called. Contributed by Hunter Hogan (#15);
  layouts and cache reworked in #16.
- `oeis_tools.triangle_index` converts between the cells of a triangle and
  the indices of its b-file, without downloading anything:
  `locate_index`, `locate_row` and `flatten_triangle`. Contributed by
  Hunter Hogan (#17).
- `BFile.error` tells a failed download (`requests.RequestException`)
  from a malformed b-file (`ValueError`). `data` is still `None` in both
  cases.

### Changed

- `Sequence` downloads the b-file the first time `bfile` or
  `get_bfile_info()` is used, not when it is created: one request less
  when only the metadata is needed.
- REUSE 3.3: SPDX headers (MIT; MathOpenTools as organization, Enrique
  Pérez Herrero as copyright holder) in every file that takes comments,
  `REUSE.toml` for the rest and the licence text in `LICENSES/`, both in
  the source distribution; pre-commit and CI run `reuse lint`.
- The GitHub organization is now MathOpenTools: links, install
  commands and the documentation site (`mathopentools.github.io`) use the new
  name. Old GitHub links redirect; old documentation links do not.
- The README shows five badges (PyPI, CI, Python, licence,
  documentation), and its licence link works on PyPI.
- The code keeps to 79 characters per line and 72 in comments and
  docstrings (ruff `line-length = 79`, `max-doc-length = 72`). Nothing
  changes for users.
- The `dev` extra needs `twine>=6.2` (was 5.1).
- The README image and links work on PyPI, its examples show the
  current OEIS output, and the usage guide covers b-files.
- The documentation covers triangles, and its API reference shows
  parameters and return values as tables.
- The documentation link on PyPI opens the documentation site instead of
  the README.

### Fixed

- `Sequence.author` and `get_bibtex()` split the authors joined by "and"
  (A007318) and leave out the credits after them, such as "based on a
  communication from".
- `Sequence.n_id` is right when the entry has an N-number but no M-number,
  such as A213385; it was stored in `m_id`.
- `BFile.data` is `None`, not an empty list, for a b-file without terms;
  `BFile.error` says so.
- `Sequence` raises a clear `ValueError` for an ID without an OEIS entry,
  instead of a `TypeError`.

### Removed

- **INCOMPATIBLE:** Python 3.9 is no longer supported; oeis-tools needs
  Python 3.10 or later. 3.9 reached its end of life in October 2025, and
  CI can no longer test it. CI now tests Python 3.10 to 3.14.
- Dependabot (`.github/dependabot.yml`): dependencies and GitHub Actions
  are updated by hand, as in ER2.

## [0.2.1]

Earlier versions are described in the
[GitHub releases](https://github.com/MathOpenTools/oeis-tools/releases).
