# Library Management System

Django foundation for a university Library Management System (Iteration 0).

## Requirements

- Python 3.12+
- Optional: Docker (Postgres via `docker-compose.yml`)

## Setup

```bash
cd "~/Desktop/uni/software engineering/project"
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and set DJANGO_SECRET_KEY for anything beyond local smoke tests
python manage.py migrate
python manage.py runserver
```

- Home: http://127.0.0.1:8000/
- Health: http://127.0.0.1:8000/health/
- Admin: http://127.0.0.1:8000/admin/

## Tests

```bash
source .venv/bin/activate
pytest
```

## Optional Postgres

```bash
docker compose up -d db
# In .env:
# DATABASE_URL=postgres://lms:lms@127.0.0.1:5432/lms
python manage.py migrate
```

## Project layout

```
config/           Django project package
apps/accounts/    Custom User (STAFF / MEMBER / CLIENT)
apps/catalog/     Stub (Iteration 1)
apps/circulation/ Stub
apps/reports/     Stub
apps/common/      Health + home
templates/        Base templates
static/           CSS/JS
fixtures/         Seed data (later)
docs/             Documentation stubs
tests/            pytest suite
```

## Next

Iteration 1 — catalog MVP (books, copies, basic browse/search).
