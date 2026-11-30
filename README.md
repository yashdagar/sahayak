<div align="center">

<img src="app/assets/illustrations/welcome.jpg" alt="An elderly woman speaks into her phone and a filled form appears" width="360">

# Sahayak

**Speak. We fill the form.**
बोलिए, फ़ॉर्म हम भरेंगे।

A voice-first assistant that helps people who cannot read find the welfare schemes they qualify for and apply for them, just by talking, in Hindi, Awadhi or Bhojpuri.

<a href="https://sahayak-voice.netlify.app"><img alt="Open the live app" src="https://img.shields.io/badge/OPEN_THE_LIVE_APP-0B0B0C?style=for-the-badge&logo=googlechrome&logoColor=E8A33D"></a>
<a href="docs/screens.md"><img alt="See every screen" src="https://img.shields.io/badge/SEE_EVERY_SCREEN-E8A33D?style=for-the-badge&logoColor=0B0B0C"></a>
<a href="docs/design-system.md"><img alt="Design system" src="https://img.shields.io/badge/DESIGN_SYSTEM-5E5D63?style=for-the-badge"></a>
<a href="#run-it-locally"><img alt="Run it locally" src="https://img.shields.io/badge/RUN_IT_IN_ONE_COMMAND-1F7A4D?style=for-the-badge&logo=docker&logoColor=white"></a>

<img src="docs/media/tour.gif" alt="A tour of the app: language, welcome, log in, profile, applications" width="260">

![Flutter](https://img.shields.io/badge/Flutter-3.50-02569B?logo=flutter&logoColor=white)
![Dart](https://img.shields.io/badge/Dart-3.14-0175C2?logo=dart&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688?logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker_Compose-ready-2496ED?logo=docker&logoColor=white)
![Sarvam](https://img.shields.io/badge/Voice-Sarvam_AI-111111)
![Mem0](https://img.shields.io/badge/Memory-Mem0-111111)
![Lottie](https://img.shields.io/badge/Animations-Lottie-00DDB3)
![Netlify](https://img.shields.io/badge/Web-Netlify-00C7B7?logo=netlify&logoColor=white)

[Problem](#the-problem) · [How it works](#what-sahayak-does) · [Screens](#screens) · [Design](#design) · [Run](#run-it-locally) · [Scripts](#scripts) · [Architecture](#architecture) · [Hackathon](#hackathon-checklist) · [Docs](#docs)

</div>

## The problem

Eligible rural Indians miss welfare benefits because they cannot complete the application. In J-PAL's randomised study of Delhi's widow pension, under 1% of eligible women completed the form unaided; information alone helped only literate women, while help filling the form raised applications by 41%.

Today they pay an agent or lose a day's wage at a form-filling centre, and one silent error, like a name spelled differently on Aadhaar and the ration card, causes a rejection months later.

## What Sahayak does

1. **Listens.** The user describes their life in their own words: "Pati guzar gaye, koi pension nahi milti."
2. **Asks, one thing at a time.** Age, land, income, then reads it all back for a simple "haan".
3. **Finds schemes on its own.** Fixed rules copied from official criteria decide eligibility, never an AI guess, even when the user names no scheme.
4. **Checks documents first.** Names and numbers come from documents, not speech, and mismatches are caught before applying.
5. **Fills the form in front of them.** Every field animates in with a tick, and nothing is sent without "haan, bhej do".
6. **Tracks and follows up.** "Pension kab aayegi?" gets a spoken status, and a stuck case gets a drafted complaint.

The user is never left guessing: every step the backend takes shows up as an animation and a spoken line, including lost internet, a phone call cutting the mic, or a slow network. See [docs/state-machines.md](docs/state-machines.md).

## Why voice first

The blocker is literacy, the exact skill every form demands. A translated screen still asks the user to read, and dialect speakers explain their lives in speech, not form fields. Without voice, our users cannot use it.

## Screens

<p align="center">
<img src="docs/screens/en-welcome.jpg" width="150"> <img src="docs/screens/en-home.jpg" width="150"> <img src="docs/screens/en-profile.jpg" width="150"> <img src="docs/screens/en-application-detail.jpg" width="150"> <img src="docs/screens/en-applications.jpg" width="150"> <img src="docs/screens/en-complaint-letter.jpg" width="150">
</p>

<p align="center">
<img src="docs/screens/landing-desktop.jpg" width="640" alt="The landing page">
</p>

<p align="center">
<a href="docs/screens.md"><img alt="Every screen, in English and Hindi" src="https://img.shields.io/badge/EVERY_SCREEN_IN_ENGLISH_AND_HINDI-E8A33D?style=for-the-badge"></a>
</p>

## Design

One light, warm theme: ink for the main action, saffron as the single accent, a hand-drawn icon set, illustrations and fifteen Lottie scenes. The same tokens will carry into the pitch deck.

<p align="center">
<img src="docs/design/palette.png" width="640">
</p>

<p align="center">
<a href="docs/design-system.md"><img alt="Open the design system" src="https://img.shields.io/badge/OPEN_THE_DESIGN_SYSTEM-0B0B0C?style=for-the-badge"></a>
</p>

## Status

- **Done:** accounts and security, the design system, every app screen (language, sign up, log in, home, schemes, application with consent, receipt, my applications, profile, your details), voice conversation with Hindi and English, eligibility rules, spoken and typed form filling for the pension and income certificate forms, the submitted page with a progress timeline, complaint letters, the printable receipt, a pitch landing page with an invite page, Docker Compose, CI, live site.
- **In progress:** more scheme packs, document reading, portal submission and status tracking, scheme questions, Mem0 memory. The full backlog is [issue #20](https://github.com/yashdagar/sahayak/issues/20).

## Demo

Video: coming soon. The three-minute walk-through will be linked here.

## Live app

- Web: https://sahayak-voice.netlify.app. Netlify serves the landing page at `/` and the Flutter build at `/app/` (run `scripts/build-web.sh` and deploy `app/build/site`), and forwards `/api/` to the backend on Azure Container Apps at https://sahayak-api.wittyground-00d27ea7.malaysiawest.azurecontainerapps.io (Malaysia West, Neon database, Upstash Redis). The Render service at https://sahayak-api-iecz.onrender.com stays as a fallback.
- Backend: Render free tier from [render.yaml](render.yaml) (API and Key Value), with Postgres on Neon free tier, which does not expire. The free API sleeps after 15 idle minutes, so the page pings `/api/health` as soon as it loads to start waking it while Flutter boots.
- Deploys: merging a change under `backend/src`, `backend/pyproject.toml`, `backend/uv.lock`, `backend/Dockerfile` or `backend/alembic.ini` runs [image.yml](.github/workflows/image.yml). It builds `ghcr.io/yashdagar/sahayak-api:<sha>`, rolls Azure onto that image and waits for `/api/health`, then calls Render's deploy hook. Tests and Markdown never redeploy. Azure signs in with OpenID Connect (repository variables `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `AZURE_API_URL`; no Azure password in GitHub), and Render uses the `RENDER_DEPLOY_HOOK` secret. Each target is skipped while its settings are missing.

## Run it locally

```bash
docker compose up --build
```

Open http://localhost:3000. No `.env` file or API keys are needed; features that need a key say "key not set". The first build compiles the Flutter web app and takes a few minutes.

On start the API applies database migrations, then loads demo data into an empty database (never in production, never twice):

- `kamla@example.com` / `Gaon2026pension`: Kamla Devi, a conversation half-way through intake.
- `ramesh@example.com` / `Kendra2026seva`: Ramesh Yadav, a CSC operator with no history.

`docker compose down -v` wipes the volumes so the next start seeds again. If you ran the stack before migrations existed, run that once.

## Configuration

Copy `.env.example` to `.env` to change anything. Every variable is optional.

- `JWT_SECRET`: signing key for access tokens. A random one is generated per start when unset, which signs everyone out on restart.
- `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`: credentials for the bundled Postgres.
- `CORS_ORIGINS`: comma-separated origins allowed to call the API directly.
- `SARVAM_API_KEY`: enables Sarvam speech-to-text and text-to-speech.
- `GROQ_API_KEY`: Groq, the fast model that understands each answer.
- `GEMINI_API_KEY`: Google Gemini. Either key turns the language model features on.
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM`: send the forgot-password link by email. Without them, forgot password answers that it cannot send right now.
- `APP_URL`: the site the reset link opens; defaults to the first `CORS_ORIGINS` entry.
- `SEED_DEMO_DATA`: `true` in Docker Compose, off everywhere else. Loads `backend/src/sahayak/seed/demo.json` into an empty database.

## Architecture

- `app/`: Flutter app for web, Android and iOS. Riverpod state, go_router navigation, and a design system in `lib/core/design` (tokens, type scale, buttons, fields, messages). Light theme, black reserved for the main action, saffron as the single accent. See [docs/design-system.md](docs/design-system.md).
- `backend/`: FastAPI service in Python 3.12, managed with uv. Data model, multi-person accounts and the form catalog: [docs/data-model.md](docs/data-model.md). Agent skeleton: [docs/agents.md](docs/agents.md).
- `docker-compose.yml`: Postgres (users, conversations, applications), Redis (sessions, rate limits, idempotency), the API, and nginx serving the Flutter web build on port 3000 with `/api` proxied to the backend.

## Security

Written from scratch in `backend/src/sahayak`:

- Passwords hashed with Argon2id (3 passes, 64 MiB, 4 lanes, 16-byte salt), with a policy that rejects short, common or email-based passwords.
- 15-minute JWT access tokens and 14-day refresh tokens that rotate on every use; reusing an old refresh token signs out the whole session.
- Account lockout after repeated failed logins, with the same error for unknown emails and wrong passwords.
- Sliding-window rate limits per client on every route, stricter on auth, kept in Redis so they hold across restarts and instances.
- Request body size limits, strict CORS, and security headers on every response.
- Refresh tokens stored only as SHA-256 hashes in Redis with an expiry, and in secure storage on the device.
- Every mutating API call except auth needs an `Idempotency-Key` header. A retry with the same key gets the first response back (`Idempotent-Replayed: true`) instead of doing the work twice; the same key with a different body is refused.
- One JSON log line per request with a request ID (`X-Request-ID`), method, path, status and duration. Bodies, tokens and query strings are never logged.
- `/api/health` checks Postgres and Redis; if either is down it fails and the app stops until it is back.

## Quality

- Backend: pytest, ruff, mypy strict.
- App: flutter test, flutter analyze, dart format.
- CI runs all of these plus `docker compose up` with no `.env` on every pull request.

## Workflow

- Every change gets its own branch, for example `feat/voice` or `fix/mic-timeout`. Nobody commits to `main` directly.
- Open a pull request using the template. The title follows `type(scope): summary`, with one `type:` label and at least one `area:` label.
- The pipeline for every change: implement, open the PR, code review, fix, review again, then merge into `main`. CI and the PR check must pass first. Authors merge their own pull requests once that is done.
- Web deploys to Netlify are manual and only when the maintainer says so.
- Setup, the local check script and the conventions are in [CONTRIBUTING.md](CONTRIBUTING.md). Run `scripts/check.sh` before pushing.

## Scripts

- `docker compose up --build`: the whole stack on http://localhost:3000.
- `docker compose down -v`: stop it and wipe the volumes so the demo data seeds again.
- `scripts/check.sh [backend|app|all]`: everything CI runs, locally.
- `cd backend && uv run pytest`, `uv run ruff check .`, `uv run mypy --strict src`: the backend checks one by one.
- `cd app && flutter test`, `flutter analyze`: the app checks.
- `cd app && flutter run -d chrome --dart-define=API_BASE_URL=http://localhost:8000`: run the app against a local API.
- `cd app/tool && uv run python animations.py`: regenerate the Lottie scenes.

## Hackathon checklist

The Scaler x Wispr Flow Round 2 rules, and where we stand. The full plan is [docs/plan.md](docs/plan.md).

- [x] Public repo with `docker-compose.yml`; `docker compose up` opens the app on port 3000.
- [x] Starts with no `.env` and no secret keys; a feature that needs a key says "key not set".
- [x] [.env.example](.env.example) lists every variable.
- [x] Own code written during the hackathon, well over 300 lines.
- [x] Live link that matches the repo: https://sahayak-voice.netlify.app
- [ ] YouTube demo, 3 minutes or less.
- [ ] Pitch deck PDF, up to 30 pages and 10 MB.

## Docs

- [docs/screens.md](docs/screens.md): every screen, English and Hindi.
- [docs/design-system.md](docs/design-system.md): colour, type, icons, illustrations, animation, components.
- [docs/plan.md](docs/plan.md): the Round 2 rules and build plan.
- [docs/landing-plan.md](docs/landing-plan.md): the landing page and pitch deck plan, from the research.
- [docs/state-machines.md](docs/state-machines.md): every state, corner case and the tests that cover it.
- [docs/agents.md](docs/agents.md) and [docs/agent-lld.md](docs/agent-lld.md): the agents and their low-level design.
- [docs/events.md](docs/events.md): the typed events the backend streams to the app.
- [docs/data-model.md](docs/data-model.md): the data model and form catalog.
- [docs/gov-integrations.md](docs/gov-integrations.md): the government portals and the adapters planned for each.

## Develop

Backend:

```bash
cd backend
uv sync
uv run uvicorn sahayak.main:app --reload
uv run pytest
uv run ruff check . && uv run mypy src tests
```

App:

```bash
cd app
flutter pub get
flutter run -d chrome --dart-define=API_BASE_URL=http://localhost:8000
flutter test
flutter analyze
```

## Team

Built by Yash Dagar and Ansh Agrawal for the Scaler x Wispr Flow "India Runs on Voice" hackathon, Civic services track.
