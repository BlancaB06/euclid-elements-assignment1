# Euclid's Elements Explorer (Assignment 1)

Interactive master/detail desktop application exploring proofs from Euclid's Elements as a dependency tree/DAG (postulates and primal constructions as roots, directed edges to derived propositions) with a step-by-step algorithmic proof animation.

## Architecture (3-Tier Layered)

Enforced unidirectional dependency flow: `geometry_framework` -> `services` -> `gui`.

- `src/geometry_framework/` — custom Euclidean math and primitives implemented from scratch (points, vectors, lines, circles, intersections, tolerances, validation)
- `src/services/` — input validation, DAG dependency catalog/resolution, and proof-animation orchestration
- `src/gui/` — PySide6/PyQt6 master/detail desktop UI (dependency tree overview + animated proof detail view)
- `tests/` — unit and integration test suites
- `reports/coverage/` — code coverage reports (target: >= 99% statement & branch coverage)
- `docs/api/` — generated API reference documentation
- `docs/user_manual/` — step-by-step user manual and UI screenshots

## Setup & Installation

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

## Running the GUI

```powershell
.\.venv\Scripts\python.exe -m src.main
```

## Tests & Coverage

```powershell
$env:QT_QPA_PLATFORM="offscreen"
.\.venv\Scripts\python.exe -m pytest --cov=src --cov-branch --cov-report=term-missing --cov-report=html:reports/coverage/html -v
Remove-Item Env:QT_QPA_PLATFORM
```

- Verified coverage: pending initial test suite run (target >= 99%)

## Documentation

- User manual & screenshots: [docs/user_manual/README.md](docs/user_manual/README.md)
- Generated API reference: `docs/api/index.html` (regenerate with `.\.venv\Scripts\python.exe -m pdoc src -o docs\api`)

## Development Workflow

- Atomic commits and regular pushes to GitHub reflecting incremental progress across all three layers, tests, and documentation.
