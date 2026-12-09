"""The ``leetcoach`` command-line interface."""

from __future__ import annotations

import argparse
import subprocess
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from leetcoach import __version__
from leetcoach.catalog import Catalog, default_catalog
from leetcoach.errors import LeetCoachError
from leetcoach.progress import Progress, atomic_write_text, load_progress, save_progress
from leetcoach.report import (
    by_category,
    by_difficulty,
    overall,
    render_progress_md,
    render_table,
    tally_rows,
)
from leetcoach.workspace import Workspace, find_root, scaffold

PYTEST_NO_TESTS_COLLECTED = 5


class App:
    """Shared state for one command: where we are, what day it is, what we know."""

    def __init__(self, root: Path, today: date, catalog: Catalog) -> None:
        self.ws = Workspace(root)
        self.today = today
        self.catalog = catalog

    def load(self) -> Progress:
        return load_progress(self.ws.progress_path, self.catalog)

    def save(self, progress: Progress) -> None:
        save_progress(self.ws.progress_path, progress)

    def rel(self, path: Path) -> str:
        try:
            return str(path.relative_to(self.ws.root))
        except ValueError:
            return str(path)


def _days(n: int) -> str:
    return f"{n} day" if n == 1 else f"{n} days"


def cmd_next(app: App, args: argparse.Namespace) -> int:
    progress = app.load()
    problem = next((p for p in app.catalog.problems if p.slug not in progress.problems), None)
    if problem is None:
        print("Every problem has been started. Run `leetcoach due` to see reviews.")
        return 0
    print(f"Next up: #{problem.id} {problem.title} ({problem.difficulty})")
    print(f"Category: {problem.category}")
    print(f"LeetCode: {problem.leetcode_url}")
    print()
    print(f"Try it on LeetCode first, then run: leetcoach start {problem.slug}")
    return 0


def cmd_start(app: App, args: argparse.Namespace) -> int:
    problem = app.catalog.require(args.slug)
    progress = app.load()
    directory = app.ws.problem_dir(app.catalog, problem)
    created = scaffold(directory, problem)
    if progress.start(problem.slug, app.today):
        app.save(progress)
    print(f"{problem.title}: {app.rel(directory)}/")
    for path in created:
        print(f"  created {path.name}")
    if not created:
        print("  (all files already exist; nothing overwritten)")
    return 0


def cmd_test(app: App, args: argparse.Namespace) -> int:
    problem = app.catalog.require(args.slug)
    test_file = app.ws.problem_dir(app.catalog, problem) / "test_drills.py"
    if not test_file.is_file():
        raise LeetCoachError(f"{app.rel(test_file)} not found. Run: leetcoach start {problem.slug}")
    command = [sys.executable, "-m", "pytest", str(test_file), *args.pytest_args]
    code = subprocess.run(command, cwd=app.ws.root, check=False).returncode
    if code == PYTEST_NO_TESTS_COLLECTED:
        print(f"No tests in {app.rel(test_file)} yet. Add some drills and tests first.")
    return code


def cmd_done(app: App, args: argparse.Namespace) -> int:
    problem = app.catalog.require(args.slug)
    progress = app.load()
    entry = progress.record_done(problem.slug, with_help=args.with_help, today=app.today)
    app.save(progress)
    how = "with help" if args.with_help else "alone"
    assert entry.next_review is not None
    wait = (entry.next_review - app.today).days
    print(f"Logged {problem.title} ({how}), solve #{len(entry.completions)}.")
    print(f"Next review: {entry.next_review.isoformat()} (in {_days(wait)}).")
    return 0


def cmd_due(app: App, args: argparse.Namespace) -> int:
    progress = app.load()
    order = {p.slug: p.id for p in app.catalog.problems}
    due = sorted(progress.due(app.today), key=lambda item: (item[1], order[item[0]]))
    if not due:
        upcoming = [e.next_review for e in progress.problems.values() if e.next_review]
        tail = f" Next review: {min(upcoming).isoformat()}." if upcoming else ""
        print(f"Nothing due for review.{tail}")
        return 0
    rows = []
    for slug, when in due:
        problem = app.catalog.require(slug)
        late = (app.today - when).days
        rows.append([problem.slug, problem.title, problem.category, when.isoformat(), str(late)])
    print(render_table(["Slug", "Title", "Category", "Due", "Days late"], rows))
    print(f"\n{len(rows)} due. Re-solve, then: leetcoach done <slug> --alone | --with-help")
    return 0


def cmd_stats(app: App, args: argparse.Namespace) -> int:
    progress = app.load()
    headers = ["Solved", "Started", "Total", "%"]
    total = overall(app.catalog, progress)
    print(render_table(["Category", *headers], tally_rows([*by_category(app.catalog, progress)])))
    print()
    print(render_table(["Difficulty", *headers], tally_rows(by_difficulty(app.catalog, progress))))
    due = sum(1 for _ in progress.due(app.today))
    print(f"\nSolved {total.solved}/{total.total} ({total.percent}%) · {due} due for review")
    return 0


def cmd_progress(app: App, args: argparse.Namespace) -> int:
    progress = app.load()
    atomic_write_text(app.ws.progress_md_path, render_progress_md(app.catalog, progress))
    print(f"Wrote {app.rel(app.ws.progress_md_path)}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="leetcoach",
        description="Break down the NeetCode 150 into bite-sized drills.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "--root",
        type=Path,
        help="study repo folder (default: nearest folder with progress.json)",
    )
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    sub.add_parser("next", help="show the next unstarted problem").set_defaults(func=cmd_next)

    p = sub.add_parser("start", help="create the folder, notes and drill stubs for a problem")
    p.add_argument("slug")
    p.set_defaults(func=cmd_start)

    p = sub.add_parser("test", help="run pytest for one problem's drills")
    p.add_argument("slug")
    p.add_argument("pytest_args", nargs=argparse.REMAINDER, help="extra arguments for pytest")
    p.set_defaults(func=cmd_test)

    p = sub.add_parser("done", help="record a completion and schedule a review")
    p.add_argument("slug")
    how = p.add_mutually_exclusive_group(required=True)
    how.add_argument("--alone", dest="with_help", action="store_false", help="solved unaided")
    how.add_argument("--with-help", dest="with_help", action="store_true", help="needed help")
    p.set_defaults(func=cmd_done)

    sub.add_parser("due", help="list problems due for review").set_defaults(func=cmd_due)
    sub.add_parser("stats", help="progress by category and difficulty").set_defaults(
        func=cmd_stats
    )
    sub.add_parser("progress", help="regenerate PROGRESS.md").set_defaults(func=cmd_progress)
    return parser


def main(argv: Sequence[str] | None = None, *, today: date | None = None) -> int:
    """Entry point. ``today`` is injectable so tests are deterministic."""
    args = build_parser().parse_args(argv)
    root = args.root.resolve() if args.root else find_root(Path.cwd())
    app = App(root=root, today=today or date.today(), catalog=default_catalog())
    try:
        code: int = args.func(app, args)
    except LeetCoachError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return code
