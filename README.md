# Trading Card Collection Manager

Local Flask and SQLite trading-card collection manager with catalog import, ownership, filtering and dashboard views.

Local collection tool; not a hosted multi-tenant service.

[Original detailed guide](README.vi.md)

## Key features

- Manage collections, owners/binders and cards.
- Import catalog sets/cards from JSON folders.
- Search/filter and review summary statistics.

## Repository structure

| Path | Purpose |
| --- | --- |
| [`app.py`](app.py) | Flask entry point |
| [`catalog_import_dirs.py`](catalog_import_dirs.py) | Catalog import utility |
| [`templates/`](templates/) | HTML views |
| [`static/`](static/) | Browser assets |
| [`requirements.txt`](requirements.txt) | Dependencies |

## Getting started

From the repository root, use an isolated development environment and the commands appropriate for your platform.

```bash
python -m venv .venv
# Activate .venv (Windows: .\.venv\Scripts\Activate.ps1; macOS/Linux: source .venv/bin/activate)
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. Use an isolated local database for experiments; do not publish personal collection databases. Existing tracked venv and database should be cleaned in a separate reviewed change.

## Validation and maintenance

The README describes the existing files and documentation. Runtime behavior, dependencies and deployment readiness need to be verified in the target environment before relying on this project.
