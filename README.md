# Library Management System

Django implementation of the university Library Management System described in
`LMS_Project_Handoff_Complete.pdf`. See `docs/architecture.md` for how the code maps to the handoff.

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
python manage.py migrate
python manage.py create_librarian --username librarian --name "Head Librarian"
python manage.py runserver
```

Log in at http://127.0.0.1:8000/accounts/login/ with the librarian account.

For a demo, `python manage.py seed_demo` loads sample books, a member (`sara`), a loan, and a
pending request through the normal services (password `Str0ng-pass-123`).

## Workflow

1. Visitors browse the catalog (`/catalog/`) and submit a membership request (`/membership/apply/`).
2. A librarian approves the request, choosing a username and temporary password for the member.
3. The librarian adds books (`/catalog/manage/`), then records borrowing and returns (`/circulation/`).
4. Members log in to see active loans, due dates, and history (`/my/loans/`, `/my/history/`).
5. Librarians monitor statistics and overdue loans on the dashboard (`/dashboard/`).

## Tests

```bash
source .venv/bin/activate
pytest
```

Tests are named after the handoff acceptance criteria (AC-xx) and business rules (BR-xx).

## Optional Postgres

```bash
docker compose up -d db
# In .env:
# DATABASE_URL=postgres://lms:lms@127.0.0.1:5432/lms
python manage.py migrate
```

## Project layout

```
config/            Django project package
apps/accounts/     User accounts, librarians, login (Authentication)
apps/catalog/      Books, search, catalog maintenance (UC-01, UC-02)
apps/membership/   Membership requests and members (UC-03 – UC-05)
apps/circulation/  Borrowing, returns, member loan views (UC-06, UC-07)
apps/dashboard/    Librarian dashboard (UC-08)
apps/common/       Shared helpers, health check, home page
templates/         Server-rendered pages (Bootstrap)
tests/             pytest suite
```
