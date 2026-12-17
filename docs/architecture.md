# Architecture (stub)

## Layout

- `config/` — Django settings, URLs, WSGI/ASGI
- `apps/accounts` — custom `User` (roles: STAFF, MEMBER, CLIENT)
- `apps/catalog` — books/copies (Iteration 1+)
- `apps/circulation` — loans/returns (later)
- `apps/reports` — reporting views (later)
- `apps/common` — shared utilities, health check, home page

## Defaults

- Auth: username login; email required/unique
- IDs: integer primary keys (`BigAutoField`)
- DB: SQLite by default; optional Postgres via `DATABASE_URL` + `docker-compose.yml`
- Tests: pytest-django
