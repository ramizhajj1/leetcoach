# LeetCoach

Break down the NeetCode 150 into bite-sized drills.

[![CI](https://github.com/ramizhajj1/leetcoach/actions/workflows/ci.yml/badge.svg)](https://github.com/ramizhajj1/leetcoach/actions/workflows/ci.yml)

## Why it exists

Grinding through problem lists tends to go one of two ways: you solve a problem
once and forget it a week later, or you get stuck, read the solution, and learn
less than you think. LeetCoach is a small study workflow that targets both:

- **Drills instead of one big leap.** Each problem gets split into 3-5 small
  functions that build up to the full solution, each with its own tests.
- **Reviews that come back at the right time.** Every completion schedules a
  spaced-repetition review, so problems resurface before you forget them.

It's a GitHub template: each learner gets their own repo, with their notes,
drills and progress under version control.

## Features

- The full [NeetCode 150](https://neetcode.io/practice) in NeetCode order,
  stored as data in [`leetcoach/data/problems.json`](leetcoach/data/problems.json)
- `leetcoach` CLI to pick the next problem, scaffold it, test it and log it
- Spaced repetition: reviews after 1, 3, 7, 14 and 30 days; needing help resets
  the problem to 1 day
- Terminal stats by category and difficulty, plus a generated
  [`PROGRESS.md`](PROGRESS.md)
- Plain files only: `progress.json`, Markdown notes and pytest drills, no
  database or account

## Quick start

1. Click **Use this template** on GitHub to create your own copy, then clone it:

   ```bash
   git clone https://github.com/<you>/<your-repo>.git
   cd <your-repo>
   ```

2. Install it (Python 3.10+):

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -e ".[dev]"
   ```

3. Find your first problem:

   ```bash
   leetcoach next
   ```

## Study workflow

1. **Try the problem on LeetCode first.** `leetcoach next` gives you the link.
   Give it an honest attempt before breaking it down.
2. **Scaffold it:**

   ```bash
   leetcoach start contains-duplicate
   ```

   This creates `problems/01-arrays-hashing/contains-duplicate/` with:
   - `problem.md`: the title, a link to the original on LeetCode, and empty
     Statement, Examples and Constraints sections. If you want a copy to work
     from, paste the statement in yourself.
   - `notes.md`: link, difficulty and empty sections for Pattern, Key insight,
     Mistakes and Complexity
   - `drills.py`: where the drills go
   - `test_drills.py`: tests for the drills

3. **Solve the drills** in `drills.py`, from the smallest step up to the full
   problem.
4. **Test them:**

   ```bash
   leetcoach test contains-duplicate          # extra args go to pytest, e.g. -x -k drill_2
   ```

5. **Log it**, honestly:

   ```bash
   leetcoach done contains-duplicate --alone       # solved without help
   leetcoach done contains-duplicate --with-help   # needed hints or a solution
   leetcoach progress                              # refresh PROGRESS.md
   ```

6. **Review** whatever is due, then log it again with `done`:

   ```bash
   leetcoach due
   leetcoach stats
   ```

| Command | What it does |
| --- | --- |
| `leetcoach next` | Show the next unstarted problem, in NeetCode order |
| `leetcoach start <slug>` | Create the problem folder, notes and drill stubs (never overwrites) |
| `leetcoach test <slug>` | Run pytest for that problem only |
| `leetcoach done <slug> --alone \| --with-help` | Record a completion and schedule the next review |
| `leetcoach due` | List problems due for review, most overdue first |
| `leetcoach stats` | Progress tables by category and difficulty |
| `leetcoach progress` | Regenerate `PROGRESS.md` from `progress.json` |

### Pairing with an AI coding assistant

LeetCoach works well with an AI coding assistant such as Claude Code. Ask it to
write the drills and tests for a problem, give you graduated hints when you're
stuck, and review your solution's complexity, without writing the solution for
you. Keep your assistant's instructions in a local file that isn't committed,
if you like.

## Project structure

```text
.
├── leetcoach/              # the CLI package
│   ├── data/problems.json  # NeetCode 150 catalog: the single source of truth
│   ├── catalog.py          # loads and validates the catalog
│   ├── scheduling.py       # spaced-repetition rules (pure functions)
│   ├── progress.py         # progress.json model, validation and atomic writes
│   ├── workspace.py        # repo layout and problem scaffolding
│   ├── report.py           # terminal tables and PROGRESS.md
│   └── cli.py              # argparse commands
├── tests/                  # tests for the tool itself
├── problems/               # your drills, one folder per problem (starts empty)
├── progress.json           # your progress (starts empty)
├── PROGRESS.md             # generated progress report
├── pyproject.toml          # packaging and tool config (ruff, mypy, pytest)
├── Makefile                # install, lint, format, test, check
└── .github/workflows/ci.yml
```

## Design choices

- **Data-driven catalog.** Problems, categories and order live in one JSON
  file. The code never hard-codes a problem, and the loader checks invariants
  (unique slugs, sequential ids, known categories, category order) so a bad edit
  fails loudly.
- **Spaced repetition as pure functions.** The scheduling rules in
  `scheduling.py` take "today" as an argument and touch no files or clocks,
  which makes them trivial to test. Each problem sits on a ladder of
  1, 3, 7, 14, 30 days: solving alone climbs a step, solving with help drops
  back to 1 day, and the top step repeats every 30 days.
- **Safe, plain-text state.** `progress.json` is validated on load, so a typo
  gives a clear error rather than a crash. It is written atomically (temp file,
  fsync, rename), so an interrupted write can't corrupt it.
- **Tested core, separate from your drills.** `pytest` (and CI) run only
  `tests/`, using temp folders and a fixed date. Your drill tests run through
  `leetcoach test <slug>`, so unfinished drills never break CI.
- **Few dependencies.** Standard library plus pytest. Strict mypy and ruff keep
  the code honest.

## Contributing

Issues and pull requests are welcome. Keep changes small and focused.

```bash
make install   # editable install with dev tools + pre-commit hooks
make check     # ruff, mypy and the test suite, the same as CI
```

Please add or update tests for behaviour changes. Don't contribute solutions:
the template stays solution-free.

## A note on problem content

This project doesn't include LeetCode's problem statements. Each problem links
to the original on LeetCode, and drills are written in our own words. Each
`problem.md` starts empty, for your own reference copy. Statements are
LeetCode's copyrighted text, so if your repo is public, consider leaving them
out or making your repo private. LeetCode and NeetCode
are the property of their respective owners; this project isn't affiliated with
either.

## License

[MIT](LICENSE) © Ramiz Hajj
