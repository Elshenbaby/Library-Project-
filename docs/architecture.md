# Architecture

Implements the *LMS Project Handoff — Working Draft v1.0* (`LMS_Project_Handoff_Complete.pdf`).
Requirement identifiers (FR, BR, NFR, AC, UC) in code comments and tests refer to that document.

## Stack

Django (agreed substitute for the handoff's FastAPI + SQLAlchemy stack), server-rendered
templates with Bootstrap, SQLite by default, PostgreSQL via `DATABASE_URL`.

## Layers (NFR-07)

Each module separates:

| File           | Layer                                         |
|----------------|-----------------------------------------------|
| `views.py`     | Routes / controllers                          |
| `forms.py`     | Input validation                              |
| `services.py`  | Business rules (raise `BusinessRuleError`)    |
| `selectors.py` | Data access and derived quantities            |
| `models.py`    | Tables (names match handoff §14)              |

## Modules

| App                | Handoff module            | Use cases    | Tables |
|--------------------|---------------------------|--------------|--------|
| `apps.accounts`    | Authentication            | (access)     | `user_accounts`, `librarians` |
| `apps.catalog`     | Catalog Management        | UC-01, UC-02 | `books` |
| `apps.membership`  | Membership + Member Mgmt  | UC-03–UC-05  | `membership_requests`, `members` |
| `apps.circulation` | Circulation + Member Services | UC-06, UC-07 | `borrowing_transactions`, `borrowing_items`, `return_transactions`, `return_items` |
| `apps.dashboard`   | Dashboard / Administration | UC-08       | — |

## Key rules

- Loan period 14 days, max 5 outstanding copies per member: `apps/circulation/constants.py`.
- Available quantity and outstanding copies are derived, never stored (`apps/circulation/selectors.py`).
- Overdue is derived: open loan with `due_date` before today.
- Borrowing and returns run in one DB transaction with row locks (`select_for_update`) on the member,
  books, or loan involved (NFR-05).
- Account provisioning (agreed option from §14.2): approving a request creates the `members` row and a
  MEMBER `user_accounts` row with a librarian-chosen temporary password.
- Deactivating a member sets `members.status = INACTIVE` and disables the login account; reactivation
  reverses both.
- Every book with borrowing history is kept, including books whose loans are fully returned; only books
  without history can be removed (BR-14, which also preserves historical records for FR-28).
