from __future__ import annotations

import json
import os
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest

from leetcoach.catalog import Catalog
from leetcoach.errors import ProgressError
from leetcoach.progress import Progress, load_progress, parse_progress, save_progress

TODAY = date(2026, 1, 5)


def _entry(**overrides: Any) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "started": "2026-01-01",
        "completions": [{"date": "2026-01-02", "with_help": False}],
        "step": 1,
        "next_review": "2026-01-03",
    }
    entry.update(overrides)
    return entry


def test_missing_file_means_empty_progress(tmp_path: Path, catalog: Catalog) -> None:
    assert load_progress(tmp_path / "progress.json", catalog).problems == {}


def test_round_trip(tmp_path: Path, catalog: Catalog) -> None:
    path = tmp_path / "progress.json"
    progress = Progress()
    progress.start("two-sum", TODAY)
    progress.record_done("contains-duplicate", with_help=True, today=TODAY)
    save_progress(path, progress)
    assert load_progress(path, catalog) == progress
    assert json.loads(path.read_text())["version"] == 1


def test_record_done_starts_and_schedules() -> None:
    progress = Progress()
    entry = progress.record_done("two-sum", with_help=False, today=TODAY)
    assert entry.started == TODAY
    assert entry.step == 1
    assert entry.next_review == TODAY + timedelta(days=1)
    later = TODAY + timedelta(days=1)
    entry = progress.record_done("two-sum", with_help=False, today=later)
    assert (entry.step, entry.next_review) == (2, later + timedelta(days=3))
    assert len(entry.completions) == 2


def test_start_is_idempotent() -> None:
    progress = Progress()
    assert progress.start("two-sum", TODAY)
    assert not progress.start("two-sum", TODAY + timedelta(days=9))
    assert progress.problems["two-sum"].started == TODAY


def test_due_includes_today_and_overdue_only() -> None:
    progress = Progress()
    progress.record_done("two-sum", with_help=False, today=TODAY)  # due TODAY+1
    progress.record_done("valid-anagram", with_help=False, today=TODAY - timedelta(days=5))
    progress.start("contains-duplicate", TODAY)  # never completed: never due
    assert [slug for slug, _ in progress.due(TODAY)] == ["valid-anagram"]
    tomorrow = TODAY + timedelta(days=1)
    assert sorted(slug for slug, _ in progress.due(tomorrow)) == ["two-sum", "valid-anagram"]


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ([], "JSON object"),
        ({"version": 2, "problems": {}}, "version"),
        ({"version": 1, "problems": []}, "keyed by slug"),
        ({"version": 1, "problems": {"not-a-problem": _entry()}}, "unknown problem"),
        ({"version": 1, "problems": {"two-sum": "x"}}, "must be an object"),
        ({"version": 1, "problems": {"two-sum": _entry(started="05/01/2026")}}, "YYYY-MM-DD"),
        ({"version": 1, "problems": {"two-sum": _entry(started="2026-02-30")}}, "invalid date"),
        ({"version": 1, "problems": {"two-sum": _entry(step=6)}}, "step"),
        ({"version": 1, "problems": {"two-sum": _entry(step=True)}}, "step"),
        ({"version": 1, "problems": {"two-sum": _entry(completions={})}}, "list"),
        (
            {"version": 1, "problems": {"two-sum": _entry(completions=[{"date": "2026-01-02"}])}},
            "with_help",
        ),
        ({"version": 1, "problems": {"two-sum": _entry(next_review=None)}}, "next_review"),
        (
            {"version": 1, "problems": {"two-sum": _entry(completions=[])}},
            "no completions",
        ),
    ],
)
def test_invalid_progress_is_rejected(data: Any, message: str, catalog: Catalog) -> None:
    with pytest.raises(ProgressError, match=message):
        parse_progress(data, catalog)


def test_invalid_json_is_rejected(tmp_path: Path, catalog: Catalog) -> None:
    path = tmp_path / "progress.json"
    path.write_text("{oops")
    with pytest.raises(ProgressError, match="not valid JSON"):
        load_progress(path, catalog)


def test_failed_write_keeps_old_file_and_leaves_no_temp_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "progress.json"
    path.write_text("original")

    def fail(src: str, dst: str) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", fail)
    progress = Progress()
    progress.start("two-sum", TODAY)
    with pytest.raises(OSError, match="disk full"):
        save_progress(path, progress)
    assert path.read_text() == "original"
    assert [p.name for p in tmp_path.iterdir()] == ["progress.json"]
