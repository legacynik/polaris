"""`python3` inside the commands these tests run is the interpreter running the tests.

2026-12-21: Homebrew moved `python3` to 3.15, which has no pytest; 34 tests failed with
«No module named pytest» whatever the code did. The commands keep their real spelling and run
through red_check's shell; only the `python3` they find on PATH is pinned.
"""
from __future__ import annotations

import os
import sys

import pytest


@pytest.fixture(autouse=True)
def python3_is_this_interpreter(tmp_path_factory, monkeypatch):
    bin_dir = tmp_path_factory.getbasetemp() / "python3-bin"
    link = bin_dir / "python3"
    if not link.exists():
        bin_dir.mkdir(exist_ok=True)
        link.symlink_to(sys.executable)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}")
