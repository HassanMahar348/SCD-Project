# Instagram Clone

## Overview

This project is a Flask and SQLAlchemy Instagram-inspired social application with responsive Jinja templates and Vanilla JavaScript. It includes authentication, posts/feed, stories, profiles/follows, Explore/search, Reels, Direct Messages, notifications, saved posts and settings.

## Technology Stack

- Python 3 and Flask
- Flask-Login
- Flask-SQLAlchemy
- Flask-WTF / CSRF
- Flask-Migrate
- SQLAlchemy
- PostgreSQL in the intended configured environment
- SQLite for isolated automated tests
- Pillow
- Jinja2
- HTML, CSS and Vanilla JavaScript
- pytest

## Main Features

- Username/email registration and login
- Secure password hashing and CSRF-protected logout
- Authenticated feed and post creation
- Post likes, comments, sharing and saves
- Stories and story seen tracking
- Profiles, profile editing and follow/unfollow
- Explore/search
- Reels upload/feed and interactions
- Direct-message conversations and polling
- Notifications and read state
- Account settings and saved posts

## Requirements

- Python 3.10 or newer recommended
- PostgreSQL for normal application configuration
- Dependencies in `requirements.txt`
- Node.js for optional JavaScript syntax checking

## Installation

Windows PowerShell:

```powershell
cd C:\path\to\InstaClone_new
py -3 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Configure `.env` with a strong `SECRET_KEY`, the approved `DATABASE_URL` and optional application settings. Do not commit `.env` or credentials.

Start:

```powershell
py -3 run.py
```

The normal application requires PostgreSQL configuration. Do not point it at an unknown or existing database without permission and a reviewed schema state.

## Tests

Tests use isolated in-memory SQLite and must not be used to modify PostgreSQL:

```powershell
py -3 -m pytest -q
node --check app/static/js/app.js
```

Actual test status is documented in `TESTING_REPORT.md`.

## Database Safety

- Do not reset, drop, recreate or migrate the existing PostgreSQL database.
- Do not seed or modify existing accounts/media/data merely for testing.
- Do not change database credentials or `.env`.
- This repository's test configuration is isolated.

## Project Structure

```text
app/
  auth/
  main/
  static/
  templates/
tests/
config.py
run.py
requirements.txt
PROJECT_REPORT.md
TESTING_REPORT.md
PROJECT_FINAL_STATUS.md
```

## Submission Documents

- `PROJECT_REPORT.md`
- `TESTING_REPORT.md`
- `PROJECT_FINAL_STATUS.md`

## Limitations

- Direct messages use polling in the current architecture.
- Reels codec support is browser/platform-dependent.
- Browser screenshot verification requires available browser automation.
- Production PostgreSQL or deployment readiness must be verified separately.
