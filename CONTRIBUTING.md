# Contributing

## Branching

- Work on feature branches (e.g. `feature/iteration-0-foundation`).
- Prefer small conventional commits: `feat:`, `fix:`, `docs:`, `test:`, `chore:`.

## Local checks

```bash
source .venv/bin/activate
python manage.py check
pytest
```

## Scope

- Follow `LMS_Project_Handoff_Complete.pdf`; keep FR/BR/NFR/AC/UC identifiers stable.
- Do not change the finalized rules (14-day loans, 5-copy limit, quantity-based inventory,
  librarian-only circulation, partial returns, indefinite membership) without agreement.
- Keep secrets out of git (use `.env`; never commit real keys).
- Ask before renaming the Desktop project path or adding optional MVP extensions (fines, reservations, etc.).
