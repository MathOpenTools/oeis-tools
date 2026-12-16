# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2025 Enrique Pérez Herrero

"""Pytest configuration for local source imports."""

import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
src_path = str(SRC_DIR)
if src_path not in sys.path:
    sys.path.insert(0, src_path)
