# Book Sharing App — Coding Agent Guide

Full project documentation is in [`DOCUMENTATION.md`](./DOCUMENTATION.md). Read it before making changes.

## Quick Reference

### Stack
- **Backend**: Flask 3 + SQLAlchemy 2, application factory pattern (`src/app.py`)
- **Database**: SQLite at `instance/bookshare.db`
- **Auth**: Flask-Login + Flask-WTF (CSRF on all forms)
- **Package manager**: `uv` only — never use pip directly

### Project Layout
```
src/
├── app.py          # create_app() factory
├── extensions.py   # db, login_manager, etc.
├── models/         # one file per SQLAlchemy model
├── routes/         # one Blueprint per feature
├── forms/          # WTForms definitions
└── templates/      # Jinja2 templates
```

### Running Locally
```bash
uv sync
uv run python run.py          # dev server on http://127.0.0.1:5000
```

### Running Tests
```bash
uv run pytest
```

### Database
```bash
flask db migrate -m "description"   # after model changes
flask db upgrade                    # apply migrations
```

### First-Time Setup
Register with invite code `INITIAL`.

## Key Conventions
- Routes are Blueprints registered in `src/app.py`
- Forms validate all user input server-side; never skip validation
- Only owners can edit/hide their books; enforce in route handlers
- Use `@login_required` on every authenticated route
