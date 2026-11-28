# Contributing

## Setup

You need:

- Docker with Compose v2.
- [uv](https://docs.astral.sh/uv/) 0.13 or newer. uv installs Python 3.12 itself.
- Flutter 3.50.1 (Dart 3.14), only if you touch `app/`.
- GitHub CLI (`gh`), signed in.

No API keys are needed to run or test anything. Copy `.env.example` to `.env` only if you have real keys; without them the features that need one answer "key not set".

```bash
git clone https://github.com/yashdagar/sahayak.git
cd sahayak
docker compose up --build          # whole stack on http://localhost:3000
```

Backend on its own, with hot reload:

```bash
docker run -d --name sahayak-redis -p 6379:6379 redis:7.4-alpine
cd backend
uv sync
uv run uvicorn sahayak.main:app --reload    # SQLite by default, Redis on localhost:6379
```

## Before you push

```bash
scripts/check.sh backend    # or: app, all
```

It runs exactly what CI runs: ruff, ruff format, mypy strict and pytest for the backend; dart format, flutter analyze and flutter test for the app. Push only when it passes.

CI runs only what a change can break. `backend` runs when `backend/` changes, `app` when `app/` changes (not `app/tool/`), and `compose` when either changes outside tests, or `docker-compose.yml` changes. Markdown files never trigger them, and any edit to `ci.yml` runs all three. A skipped job counts as passing for the `protect-main` ruleset. `conventions` runs on every PR.

## Branches and pull requests

- Never push to `main`. Branch from the latest `main`: `feat/...`, `fix/...`, `docs/...`, `chore/...`.
- One logical change per pull request. Squash fixup commits before review; after review starts, add commits on top instead of rewriting.
- Title: `type(scope): summary`, at most 72 characters, for example `feat(forms): add e-Shram form definition`.
- Fill every section of the template (Summary, Verified, Not verified, Notes). Say plainly what you did not verify.
- Labels: exactly one `type:` label and at least one `area:` label.
- All four checks (backend, app, compose, conventions) must pass and the branch must be up to date with `main`. Then ask @yashdagar to merge; only he merges into `main`.

## Code conventions

- Match the code around you: naming, structure, idioms.
- No comments in code, including tests. Put the reasoning in the commit message.
- Commit messages: a short imperative subject, and the why in the body when it is not obvious.
- Docs, UI text and messages: no em dashes or en dashes; use a hyphen or a comma.
- Animations: Lottie files in `app/assets/animations` are generated. Edit `app/tool/animations.py` and run `python3 app/tool/animations.py`; never hand-edit the JSON. Keep each file under 64 KB (a test checks it), and use `AppLottie`, which shows a still frame when the device asks for reduced motion.
- App text: never hard-code a user-facing string. Add it to both `app/lib/l10n/app_en.arb` and `app/lib/l10n/app_hi.arb` and read it with `AppLocalizations.of(context)`. A test fails if a key is missing or left untranslated in Hindi.
- Python: add dependencies only with `uv add`; type everything (mypy strict); async all the way down.
- Tests check behaviour through the public interface (inputs, outputs, HTTP responses, emitted events), one behaviour per test, with a name that states it. Fake only the boundaries: the language model, speech, SMS, the clock, Redis (`fakeredis`). Never call a real external service in tests.

## Database changes

Every schema change is an Alembic migration in `backend/src/sahayak/migrations/versions`. Nothing creates tables at runtime; the API runs `python -m sahayak.core.migrations`, then `python -m sahayak.schemes` (scheme reference data, every environment), then the demo seed, before it starts.

```bash
cd backend
export DATABASE_URL=sqlite+aiosqlite:///./autogen.db
uv run alembic upgrade head
uv run alembic revision --autogenerate -m "add people table"
rm autogen.db
```

Read the generated file before committing it: autogenerate misses renames and data moves. `tests/test_migrations.py` fails if the models and the migrations disagree, and CI boots Compose from an empty database. Demo data lives in `backend/src/sahayak/seed/demo.json`; update it when a change makes it invalid.

## Rules for the product

- Eligibility is decided only by `sahayak.eligibility`. No agent or prompt decides it.
- No silent fallbacks. If a dependency is down or a key is missing, fail clearly.
- Aadhaar numbers and OTPs are never stored, logged or sent to a model.
- Every greeting or welcome ends with a question.
- Every mutating API call outside `/api/auth` needs an `Idempotency-Key` header.

## Where things are

- `docs/plan.md`: phases and stack.
- `docs/state-machines.md`: every user-facing state and how it is tested.
- `docs/agents.md`: the agent skeleton and how to add states, routers, generators and evaluators.
- `docs/data-model.md`: tables, multi-person accounts, the form catalog, and choosing which person a session is for.
- `backend/src/sahayak/forms/catalog/`: field catalog and form definitions as data.
