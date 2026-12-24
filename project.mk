# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Enrique Pérez Herrero
# Project-specific make settings and targets (the repo owns this file).
# The Makefile (managed by the template) includes it first, so any
# *_CMD set here replaces the default for KIND=python.

# The author's common checks (YAML, Markdown…) only report: CI does
# not run them.
LINT_STRICT := 0
# The optional dependencies are extras; there is no uv.lock.
UV          := uv run --no-sync
SETUP_CMD   := uv venv --allow-existing && \
               uv pip install -e ".[dev,plot,docs]"
FORMAT_CMD  := $(UV) ruff format . && $(UV) ruff check --fix .
# REUSE 3.3: every file with its licence and copyright
LINT_CMD    := $(UV) ruff format --check . && $(UV) ruff check . && \
               uvx reuse lint -q
TEST_CMD    := $(UV) pytest
DOCS_CMD    := $(UV) mkdocs build --strict
# The version lives in src/oeis_tools/__version__.py.
VERSION_PY  := src/oeis_tools/__version__.py
VERSION_CMD := sed -i 's/^__version__ = ".*"/__version__ = "$(VERSION)"/' \
               $(VERSION_PY)
SHOW_VERSION_CMD := sed -n 's/^__version__ = "\(.*\)"/\1/p' $(VERSION_PY)
