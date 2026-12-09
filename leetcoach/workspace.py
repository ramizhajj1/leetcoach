"""Where things live in a study repo, and scaffolding new problem folders."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from leetcoach.catalog import Catalog, Problem

PROGRESS_FILE = "progress.json"


@dataclass(frozen=True)
class Workspace:
    root: Path

    @property
    def progress_path(self) -> Path:
        return self.root / PROGRESS_FILE

    @property
    def progress_md_path(self) -> Path:
        return self.root / "PROGRESS.md"

    @property
    def problems_dir(self) -> Path:
        return self.root / "problems"

    def problem_dir(self, catalog: Catalog, problem: Problem) -> Path:
        return self.problems_dir / catalog.category_dir(problem.category) / problem.slug


def find_root(start: Path) -> Path:
    """Walk up from ``start`` to the folder holding progress.json (default: ``start``)."""
    start = start.resolve()
    for folder in (start, *start.parents):
        if (folder / PROGRESS_FILE).is_file():
            return folder
    return start


PROBLEM_TEMPLATE = """\
# {title}

Original problem: {leetcode_url}

Read the problem on LeetCode. If you want a local copy to work from, paste the
statement, examples and constraints below. This file is ignored by git, so
whatever you paste stays on your machine.

## Statement

## Examples

## Constraints
"""

NOTES_TEMPLATE = """\
# {id}. {title}

- **LeetCode:** {leetcode_url}
- **Difficulty:** {difficulty}
- **Category:** {category}

## Pattern

## Key insight

## Mistakes

## Complexity
"""

DRILLS_TEMPLATE = '''\
"""Drills for {title}.

Original problem: {leetcode_url}

Each drill is a small step towards the full problem; the last drill is the
full problem. Every drill has a one-line spec, a docstring and a signature
that raises NotImplementedError until you implement it.
"""

from __future__ import annotations
'''

TEST_DRILLS_TEMPLATE = '''\
"""Tests for the {title} drills. Run them with: leetcoach test {slug}"""

from __future__ import annotations

import drills  # noqa: F401
'''


def scaffold(directory: Path, problem: Problem) -> list[Path]:
    """Create the problem folder and its starter files.

    Existing files are never overwritten. Returns the files that were created.
    """
    directory.mkdir(parents=True, exist_ok=True)
    fields = {
        "id": problem.id,
        "slug": problem.slug,
        "title": problem.title,
        "category": problem.category,
        "difficulty": problem.difficulty,
        "leetcode_url": problem.leetcode_url,
    }
    created: list[Path] = []
    for name, template in (
        ("problem.md", PROBLEM_TEMPLATE),
        ("notes.md", NOTES_TEMPLATE),
        ("drills.py", DRILLS_TEMPLATE),
        ("test_drills.py", TEST_DRILLS_TEMPLATE),
    ):
        path = directory / name
        if not path.exists():
            path.write_text(template.format(**fields), encoding="utf-8")
            created.append(path)
    return created
