from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

import pytest

from leetcoach.cli import main
from leetcoach.workspace import find_root
from tests.conftest import TODAY, Run

PROBLEM_DIR = Path("problems/01-arrays-hashing/contains-duplicate")


def _progress(root: Path) -> dict[str, dict[str, object]]:
    data = json.loads((root / "progress.json").read_text())
    problems: dict[str, dict[str, object]] = data["problems"]
    return problems


def test_next_shows_first_problem_then_moves_on(run: Run) -> None:
    result = run("next")
    assert result.code == 0
    assert "#1 Contains Duplicate (Easy)" in result.out
    assert "leetcoach start contains-duplicate" in result.out
    run("start", "contains-duplicate")
    assert "Valid Anagram" in run("next").out


def test_start_scaffolds_problem_folder(run: Run, root: Path) -> None:
    result = run("start", "contains-duplicate")
    assert result.code == 0
    folder = root / PROBLEM_DIR
    assert sorted(p.name for p in folder.iterdir()) == [
        "drills.py",
        "notes.md",
        "problem.md",
        "test_drills.py",
    ]
    problem = (folder / "problem.md").read_text()
    assert problem.startswith("# Contains Duplicate\n")
    assert "Original problem: https://leetcode.com/problems/contains-duplicate/" in problem
    for section in ("## Statement", "## Examples", "## Constraints"):
        assert f"{section}\n" in problem
    notes = (folder / "notes.md").read_text()
    assert "https://leetcode.com/problems/contains-duplicate/" in notes
    assert "**Difficulty:** Easy" in notes
    for section in ("## Pattern", "## Key insight", "## Mistakes", "## Complexity"):
        assert section in notes
    assert "NotImplementedError" in (folder / "drills.py").read_text()
    assert "def test" not in (folder / "test_drills.py").read_text()
    assert _progress(root)["contains-duplicate"]["started"] == TODAY.isoformat()


def test_start_never_overwrites_existing_files(run: Run, root: Path) -> None:
    run("start", "contains-duplicate")
    drills = root / PROBLEM_DIR / "drills.py"
    drills.write_text("# my work\n")
    result = run("start", "contains-duplicate", today=TODAY + timedelta(days=3))
    assert "nothing overwritten" in result.out
    assert drills.read_text() == "# my work\n"
    assert _progress(root)["contains-duplicate"]["started"] == TODAY.isoformat()


def test_unknown_slug_is_a_clean_error(run: Run) -> None:
    result = run("start", "contains-duplicat")
    assert result.code == 1
    assert "unknown problem" in result.err
    assert "contains-duplicate" in result.err


def test_done_requires_exactly_one_flag(run: Run) -> None:
    with pytest.raises(SystemExit) as exc:
        run("done", "two-sum")
    assert exc.value.code == 2
    with pytest.raises(SystemExit):
        run("done", "two-sum", "--alone", "--with-help")


def test_done_schedules_reviews(run: Run, root: Path) -> None:
    result = run("done", "two-sum", "--alone")
    assert result.code == 0
    assert "Next review: 2026-01-06 (in 1 day)" in result.out
    second = run("done", "two-sum", "--alone", today=TODAY + timedelta(days=1))
    assert "(in 3 days)" in second.out
    third = run("done", "two-sum", "--with-help", today=TODAY + timedelta(days=4))
    assert "(in 1 day)" in third.out
    entry = _progress(root)["two-sum"]
    assert entry["step"] == 1
    assert entry["completions"] == [
        {"date": "2026-01-05", "with_help": False},
        {"date": "2026-01-06", "with_help": False},
        {"date": "2026-01-09", "with_help": True},
    ]


def test_due_lists_only_due_reviews(run: Run) -> None:
    assert "Nothing due for review." in run("due").out
    run("done", "two-sum", "--alone")
    run("done", "valid-anagram", "--alone", today=TODAY - timedelta(days=3))
    result = run("due")
    assert "valid-anagram" in result.out
    assert "two-sum" not in result.out
    assert "1 due." in result.out
    tomorrow = run("due", today=TODAY + timedelta(days=1)).out
    assert tomorrow.index("valid-anagram") < tomorrow.index("two-sum")  # most overdue first


def test_due_shows_next_upcoming_review_when_nothing_due(run: Run) -> None:
    run("done", "two-sum", "--alone")
    assert "Next review: 2026-01-06." in run("due").out


def test_stats_prints_tables(run: Run) -> None:
    run("done", "contains-duplicate", "--alone")
    out = run("stats").out
    assert "Category" in out and "Difficulty" in out
    arrays_row = next(line for line in out.splitlines() if line.startswith("Arrays & Hashing"))
    assert arrays_row.split()[-4:] == ["1", "1", "9", "11%"]
    assert "Solved 1/150 (1%)" in out


def test_progress_writes_markdown(run: Run, root: Path) -> None:
    run("done", "two-sum", "--alone")
    result = run("progress")
    assert result.code == 0
    text = (root / "PROGRESS.md").read_text()
    assert "**Solved 1 / 150**" in text
    assert "[Two Sum]" in text


def test_corrupt_progress_is_reported_not_crashed(run: Run, root: Path) -> None:
    (root / "progress.json").write_text('{"version": 1, "problems": {"nope": {}}}')
    result = run("next")
    assert result.code == 1
    assert "progress.json" in result.err and "nope" in result.err


def test_test_requires_started_problem(run: Run) -> None:
    result = run("test", "contains-duplicate")
    assert result.code == 1
    assert "leetcoach start contains-duplicate" in result.err


def test_test_with_no_tests_yet(run: Run) -> None:
    run("start", "contains-duplicate")
    result = run("test", "contains-duplicate", "-q")
    assert result.code == 5
    assert "No tests" in result.out


@pytest.mark.parametrize(("body", "code"), [("== 2", 0), ("== 3", 1)])
def test_test_runs_pytest_for_one_problem(run: Run, root: Path, body: str, code: int) -> None:
    run("start", "contains-duplicate")
    run("start", "two-sum")  # its (empty) tests must not be collected
    folder = root / PROBLEM_DIR
    (folder / "drills.py").write_text("def double(x: int) -> int:\n    return 2 * x\n")
    with (folder / "test_drills.py").open("a") as handle:
        handle.write(f"\n\ndef test_double() -> None:\n    assert drills.double(1) {body}\n")
    assert run("test", "contains-duplicate", "-q", "-p", "no:cacheprovider").code == code


def test_find_root_walks_up_to_progress_json(root: Path) -> None:
    nested = root / "problems" / "deep"
    nested.mkdir(parents=True)
    assert find_root(nested) == root.resolve()


def test_root_is_discovered_from_cwd(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    nested = root / "problems"
    nested.mkdir()
    monkeypatch.chdir(nested)
    assert main(["done", "two-sum", "--alone"], today=TODAY) == 0
    assert "two-sum" in _progress(root)
