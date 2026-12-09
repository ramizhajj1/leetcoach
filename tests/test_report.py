from __future__ import annotations

from leetcoach.catalog import Catalog
from leetcoach.progress import Progress
from leetcoach.report import by_category, by_difficulty, overall, render_progress_md, render_table
from tests.conftest import TODAY


def test_render_table_aligns_columns() -> None:
    table = render_table(["Name", "N"], [["a", "1"], ["long name", "100"]])
    assert table.splitlines() == [
        "Name         N",
        "---------  ---",
        "a            1",
        "long name  100",
    ]


def test_tallies(catalog: Catalog) -> None:
    progress = Progress()
    progress.record_done("contains-duplicate", with_help=False, today=TODAY)  # Easy
    progress.start("group-anagrams", TODAY)  # Medium, started only
    arrays = by_category(catalog, progress)[0]
    assert (arrays.label, arrays.solved, arrays.started, arrays.total) == (
        "Arrays & Hashing",
        1,
        2,
        9,
    )
    easy, medium, hard = by_difficulty(catalog, progress)
    assert (easy.solved, medium.solved, medium.started, hard.started) == (1, 0, 1, 0)
    assert sum(t.total for t in (easy, medium, hard)) == 150
    assert overall(catalog, progress).percent == 1


def test_progress_md_for_empty_progress(catalog: Catalog) -> None:
    text = render_progress_md(catalog, Progress())
    assert "**Solved 0 / 150** (0%)" in text
    assert "Nothing started yet" in text
    assert text.count("░" * 10) == len(catalog.categories)


def test_progress_md_lists_started_problems(catalog: Catalog) -> None:
    progress = Progress()
    progress.record_done("two-sum", with_help=True, today=TODAY)
    text = render_progress_md(catalog, progress)
    assert "[Two Sum](https://leetcode.com/problems/two-sum/)" in text
    assert "| 2026-01-05 | 2026-01-06 |" in text
    assert render_progress_md(catalog, progress) == text  # deterministic
