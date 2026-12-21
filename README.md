# Mystic Crew Card Collection Manager

Local Flask and SQLite trading-card collection manager with catalog import, ownership, filtering and dashboard views.

**Repository:** `mystic-crew-card-collection-manager`  
**Technology:** Python, Flask, SQLite, server-rendered HTML, JSON catalog import  
**Visibility:** Public  

Local collection tool; not a hosted multi-tenant service.

[Original detailed guide](README.vi.md)

## Key features

- Manage collections, owners/binders and cards.
- Import catalog sets/cards from JSON folders.
- Search/filter and review summary statistics.

## Project workflow

Import catalog → create ownership/collection entries → filter and summarize → inspect dashboard.

## Repository structure

| Path | Purpose |
| --- | --- |
| [`app.py`](app.py) | Flask entry point |
| [`catalog_import_dirs.py`](catalog_import_dirs.py) | Catalog import utility |
| [`templates/`](templates/) | HTML views |
| [`static/`](static/) | Browser assets |
| [`requirements.txt`](requirements.txt) | Dependencies |

## Getting started

Use the GitHub **Code** menu to copy the current clone URL, clone the repository, and open its root folder. Follow the environment and project-specific instructions below.

From the repository root, use an isolated development environment and the commands appropriate for your platform.

```bash
python -m venv .venv
# Activate .venv (Windows: .\.venv\Scripts\Activate.ps1; macOS/Linux: source .venv/bin/activate)
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. Use an isolated local database for experiments; do not publish personal collection databases. Existing tracked venv and database should be cleaned in a separate reviewed change.

## Verification checklist

Use a new test database, import a small catalog, create/edit collection entries and verify filtering/statistics. Back up personal databases outside Git.

These are recommended verification steps, not a claim that this README update executed builds, tests or device integration. Record the environment, inputs and observed results before relying on the project.

## License and attribution

No root-level license file was found during this review. Do not assume permission to redistribute; retain original credits and check licenses in nested projects, external libraries and assets.
