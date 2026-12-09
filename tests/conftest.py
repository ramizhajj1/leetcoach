"""Shared fixtures. Every test uses a temp folder and a fixed date."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pytest

from leetcoach.catalog import Catalog, default_catalog
from leetcoach.cli import main

TODAY = date(2026, 1, 5)


@dataclass(frozen=True)
class Result:
    code: int
    out: str
    err: str


Run = Callable[..., Result]


@pytest.fixture
def catalog() -> Catalog:
    return default_catalog()


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """A fresh study repo with an empty progress.json, like the template."""
    (tmp_path / "progress.json").write_text('{"version": 1, "problems": {}}\n')
    return tmp_path


@pytest.fixture
def run(root: Path, capsys: pytest.CaptureFixture[str]) -> Run:
    """Run the CLI against ``root`` on a given day (default: TODAY)."""

    def _run(*args: str, today: date = TODAY) -> Result:
        code = main(["--root", str(root), *args], today=today)
        captured = capsys.readouterr()
        return Result(code, captured.out, captured.err)

    return _run
