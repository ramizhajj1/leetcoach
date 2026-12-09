"""The NeetCode 150 catalog, loaded from ``leetcoach/data/problems.json``.

The JSON file is the single source of truth for which problems exist, their
order and their categories. Nothing else in the code base hard-codes them.
"""

from __future__ import annotations

import difflib
import json
import re
from dataclasses import dataclass
from functools import cache
from importlib import resources
from pathlib import Path
from typing import Any

from leetcoach.errors import CatalogError, UnknownProblemError

DIFFICULTIES: tuple[str, ...] = ("Easy", "Medium", "Hard")


@dataclass(frozen=True)
class Problem:
    id: int
    slug: str
    title: str
    category: str
    difficulty: str
    leetcode_url: str


@dataclass(frozen=True)
class Catalog:
    categories: tuple[str, ...]
    problems: tuple[Problem, ...]

    def get(self, slug: str) -> Problem | None:
        return next((p for p in self.problems if p.slug == slug), None)

    def require(self, slug: str) -> Problem:
        """Return the problem for ``slug`` or raise with close-match suggestions."""
        problem = self.get(slug)
        if problem is not None:
            return problem
        matches = difflib.get_close_matches(slug, [p.slug for p in self.problems], n=3)
        hint = f" Did you mean: {', '.join(matches)}?" if matches else ""
        raise UnknownProblemError(f"unknown problem {slug!r}.{hint}")

    def in_category(self, category: str) -> list[Problem]:
        return [p for p in self.problems if p.category == category]

    def category_dir(self, category: str) -> str:
        """Folder name for a category, e.g. ``01-arrays-hashing``."""
        index = self.categories.index(category) + 1
        return f"{index:02d}-{slugify(category)}"


def slugify(text: str) -> str:
    """``"Heap / Priority Queue"`` -> ``"heap-priority-queue"``."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def parse_catalog(data: Any) -> Catalog:
    """Build a :class:`Catalog` from decoded JSON, checking its invariants."""
    if not isinstance(data, dict):
        raise CatalogError("catalog must be a JSON object")
    categories = data.get("categories")
    raw_problems = data.get("problems")
    if not isinstance(categories, list) or not all(isinstance(c, str) for c in categories):
        raise CatalogError("catalog 'categories' must be a list of strings")
    if not isinstance(raw_problems, list):
        raise CatalogError("catalog 'problems' must be a list")

    problems: list[Problem] = []
    for index, raw in enumerate(raw_problems, start=1):
        try:
            problem = Problem(
                id=int(raw["id"]),
                slug=str(raw["slug"]),
                title=str(raw["title"]),
                category=str(raw["category"]),
                difficulty=str(raw["difficulty"]),
                leetcode_url=str(raw["leetcode_url"]),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise CatalogError(f"problem #{index} is malformed: {exc}") from exc
        if problem.id != index:
            raise CatalogError(f"problem ids must be 1..N in order; got {problem.id} at {index}")
        if problem.category not in categories:
            raise CatalogError(f"{problem.slug}: unknown category {problem.category!r}")
        if problem.difficulty not in DIFFICULTIES:
            raise CatalogError(f"{problem.slug}: unknown difficulty {problem.difficulty!r}")
        problems.append(problem)

    slugs = [p.slug for p in problems]
    if len(set(slugs)) != len(slugs):
        raise CatalogError("problem slugs must be unique")
    order = [categories.index(p.category) for p in problems]
    if order != sorted(order):
        raise CatalogError("problems must be grouped by category in category order")
    return Catalog(categories=tuple(categories), problems=tuple(problems))


def load_catalog(path: Path | None = None) -> Catalog:
    """Load a catalog from ``path``, or the bundled one when ``path`` is None."""
    if path is None:
        text = resources.files("leetcoach").joinpath("data/problems.json").read_text("utf-8")
    else:
        text = path.read_text(encoding="utf-8")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise CatalogError(f"catalog is not valid JSON: {exc}") from exc
    return parse_catalog(data)


@cache
def default_catalog() -> Catalog:
    """The bundled catalog, parsed once per process."""
    return load_catalog()
