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

- Iteration 0 is foundation only — do not add catalog/circulation features here.
- Keep secrets out of git (use `.env`; never commit real keys).
- Ask before renaming the Desktop project path or adding optional MVP extensions (fines, reservations, etc.).
