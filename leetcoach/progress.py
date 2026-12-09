"""Reading, validating and atomically writing ``progress.json``.

File format (version 1)::

    {
      "version": 1,
      "problems": {
        "contains-duplicate": {
          "started": "2026-01-05",
          "completions": [{"date": "2026-01-05", "with_help": false}],
          "step": 1,
          "next_review": "2026-01-06"
        }
      }
    }
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from leetcoach.catalog import Catalog
from leetcoach.errors import ProgressError
from leetcoach.scheduling import MAX_STEP, is_due, schedule_after

PROGRESS_VERSION = 1
_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass(frozen=True)
class Completion:
    date: date
    with_help: bool


@dataclass
class ProblemProgress:
    started: date
    completions: list[Completion] = field(default_factory=list)
    step: int = 0
    next_review: date | None = None

    @property
    def solved(self) -> bool:
        return bool(self.completions)

    @property
    def last_completed(self) -> date | None:
        return self.completions[-1].date if self.completions else None


@dataclass
class Progress:
    problems: dict[str, ProblemProgress] = field(default_factory=dict)

    def start(self, slug: str, today: date) -> bool:
        """Mark ``slug`` as started. Returns False if it already was."""
        if slug in self.problems:
            return False
        self.problems[slug] = ProblemProgress(started=today)
        return True

    def record_done(self, slug: str, *, with_help: bool, today: date) -> ProblemProgress:
        """Log a completion and schedule the next review."""
        self.start(slug, today)
        entry = self.problems[slug]
        schedule = schedule_after(entry.step, with_help=with_help, today=today)
        entry.completions.append(Completion(date=today, with_help=with_help))
        entry.step = schedule.step
        entry.next_review = schedule.next_review
        return entry

    def due(self, today: date) -> Iterator[tuple[str, date]]:
        """Yield ``(slug, next_review)`` for every review due on or before today."""
        for slug, entry in self.problems.items():
            if entry.next_review is not None and is_due(entry.next_review, today):
                yield slug, entry.next_review

    def to_json(self) -> dict[str, Any]:
        return {
            "version": PROGRESS_VERSION,
            "problems": {
                slug: {
                    "started": entry.started.isoformat(),
                    "completions": [
                        {"date": c.date.isoformat(), "with_help": c.with_help}
                        for c in entry.completions
                    ],
                    "step": entry.step,
                    "next_review": entry.next_review.isoformat() if entry.next_review else None,
                }
                for slug, entry in self.problems.items()
            },
        }


def _parse_date(value: Any, where: str) -> date:
    if not isinstance(value, str) or not _ISO_DATE.match(value):
        raise ProgressError(f"{where}: expected a YYYY-MM-DD date, got {value!r}")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ProgressError(f"{where}: invalid date {value!r}") from exc


def _parse_entry(slug: str, raw: Any) -> ProblemProgress:
    if not isinstance(raw, dict):
        raise ProgressError(f"{slug}: entry must be an object")
    started = _parse_date(raw.get("started"), f"{slug}.started")

    raw_completions = raw.get("completions", [])
    if not isinstance(raw_completions, list):
        raise ProgressError(f"{slug}.completions must be a list")
    completions: list[Completion] = []
    for i, item in enumerate(raw_completions):
        where = f"{slug}.completions[{i}]"
        if not isinstance(item, dict) or not isinstance(item.get("with_help"), bool):
            raise ProgressError(f"{where}: expected {{'date': ..., 'with_help': true|false}}")
        completions.append(Completion(_parse_date(item.get("date"), where), item["with_help"]))

    step = raw.get("step", 0)
    if not isinstance(step, int) or isinstance(step, bool) or not 0 <= step <= MAX_STEP:
        raise ProgressError(f"{slug}.step must be an integer from 0 to {MAX_STEP}")

    raw_next = raw.get("next_review")
    next_review = None if raw_next is None else _parse_date(raw_next, f"{slug}.next_review")

    if completions and (step == 0 or next_review is None):
        raise ProgressError(f"{slug}: completed problems need a step >= 1 and a next_review")
    if not completions and (step != 0 or next_review is not None):
        raise ProgressError(f"{slug}: has a review schedule but no completions")
    return ProblemProgress(started, completions, step, next_review)


def parse_progress(data: Any, catalog: Catalog) -> Progress:
    """Validate decoded JSON and turn it into a :class:`Progress`."""
    if not isinstance(data, dict):
        raise ProgressError("progress.json must contain a JSON object")
    if data.get("version") != PROGRESS_VERSION:
        raise ProgressError(f"unsupported progress version {data.get('version')!r}")
    raw_problems = data.get("problems")
    if not isinstance(raw_problems, dict):
        raise ProgressError("'problems' must be an object keyed by slug")
    problems: dict[str, ProblemProgress] = {}
    for slug, raw in raw_problems.items():
        if catalog.get(slug) is None:
            raise ProgressError(f"unknown problem slug {slug!r}")
        problems[slug] = _parse_entry(slug, raw)
    return Progress(problems)


def load_progress(path: Path, catalog: Catalog) -> Progress:
    """Load and validate progress. A missing file means no progress yet."""
    if not path.exists():
        return Progress()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ProgressError(f"{path.name} is not valid JSON: {exc}") from exc
    try:
        return parse_progress(data, catalog)
    except ProgressError as exc:
        raise ProgressError(f"{path.name}: {exc}") from exc


def save_progress(path: Path, progress: Progress) -> None:
    """Write progress atomically: a crash never leaves a half-written file."""
    text = json.dumps(progress.to_json(), indent=2) + "\n"
    atomic_write_text(path, text)


def atomic_write_text(path: Path, text: str) -> None:
    """Write to a temp file in the same folder, fsync it, then rename over ``path``."""
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise
