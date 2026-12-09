from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from leetcoach.catalog import Catalog, load_catalog, parse_catalog, slugify
from leetcoach.errors import CatalogError, UnknownProblemError

EXPECTED_CATEGORIES = (
    "Arrays & Hashing",
    "Two Pointers",
    "Sliding Window",
    "Stack",
    "Binary Search",
    "Linked List",
    "Trees",
    "Tries",
    "Heap / Priority Queue",
    "Backtracking",
    "Graphs",
    "Advanced Graphs",
    "1-D DP",
    "2-D DP",
    "Greedy",
    "Intervals",
    "Math & Geometry",
    "Bit Manipulation",
)


def test_bundled_catalog_has_150_problems_in_neetcode_category_order(catalog: Catalog) -> None:
    assert len(catalog.problems) == 150
    assert catalog.categories == EXPECTED_CATEGORIES
    assert [p.id for p in catalog.problems] == list(range(1, 151))
    assert all(catalog.in_category(c) for c in catalog.categories)


def test_bundled_catalog_fields_are_well_formed(catalog: Catalog) -> None:
    for p in catalog.problems:
        assert p.slug == slugify(p.slug)
        assert p.leetcode_url == f"https://leetcode.com/problems/{p.slug}/"
        assert p.title


def test_first_and_last_problems(catalog: Catalog) -> None:
    assert catalog.problems[0].slug == "contains-duplicate"
    assert catalog.problems[-1].category == "Bit Manipulation"


@pytest.mark.parametrize(
    ("category", "folder"),
    [
        ("Arrays & Hashing", "01-arrays-hashing"),
        ("Heap / Priority Queue", "09-heap-priority-queue"),
        ("1-D DP", "13-1-d-dp"),
        ("Bit Manipulation", "18-bit-manipulation"),
    ],
)
def test_category_dir(catalog: Catalog, category: str, folder: str) -> None:
    assert catalog.category_dir(category) == folder


def test_require_suggests_close_matches(catalog: Catalog) -> None:
    assert catalog.require("two-sum").title == "Two Sum"
    with pytest.raises(UnknownProblemError, match="Did you mean: two-sum"):
        catalog.require("two-summ")


def _minimal() -> dict[str, Any]:
    return {
        "categories": ["A", "B"],
        "problems": [
            {"id": 1, "slug": "x", "title": "X", "category": "A", "difficulty": "Easy",
             "leetcode_url": "u"},
            {"id": 2, "slug": "y", "title": "Y", "category": "B", "difficulty": "Hard",
             "leetcode_url": "u"},
        ],
    }  # fmt: skip


def test_parse_minimal_catalog() -> None:
    assert [p.slug for p in parse_catalog(_minimal()).problems] == ["x", "y"]


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda d: d["problems"][1].update(slug="x"), "unique"),
        (lambda d: d["problems"][1].update(id=7), "ids"),
        (lambda d: d["problems"][0].update(category="Z"), "unknown category"),
        (lambda d: d["problems"][0].update(difficulty="Trivial"), "unknown difficulty"),
        (lambda d: d["problems"].reverse(), "ids"),
        (lambda d: d["problems"][0].pop("title"), "malformed"),
        (lambda d: d.update(categories="A"), "categories"),
    ],
)
def test_parse_rejects_invalid_catalogs(mutate: Any, message: str) -> None:
    data = _minimal()
    mutate(data)
    with pytest.raises(CatalogError, match=message):
        parse_catalog(data)


def test_category_order_is_enforced() -> None:
    data = _minimal()
    data["categories"] = ["B", "A"]
    with pytest.raises(CatalogError, match="grouped by category"):
        parse_catalog(data)


def test_load_catalog_from_path(tmp_path: Path) -> None:
    path = tmp_path / "c.json"
    path.write_text(json.dumps(_minimal()))
    assert len(load_catalog(path).problems) == 2
    path.write_text("{not json")
    with pytest.raises(CatalogError, match="not valid JSON"):
        load_catalog(path)
