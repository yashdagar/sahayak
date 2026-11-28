<div align="center">

<img src="app/assets/illustrations/welcome.jpg" alt="An elderly woman speaks into her phone and a filled form appears" width="360">

# Sahayak

**Speak. We fill the form.**
बोलिए, फ़ॉर्म हम भरेंगे।

A voice-first assistant that helps people who cannot read find the welfare schemes they qualify for and apply for them, just by talking, in Hindi, Awadhi or Bhojpuri.

[Demo video](#demo) · [Live app](#live-app) · [Repository](https://github.com/yashdagar/sahayak) · [Plan](docs/plan.md) · [State machines](docs/state-machines.md)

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

## Status

- Done: accounts with email and password, the design system, welcome, sign up, log in and reset screens, Docker Compose, CI.
- In progress: voice conversation, agents, eligibility rules, form filling, OTP auto-read, offline handling, Mem0 memory.

## Demo

Video: coming soon.

## Live app

- Web: https://sahayak-voice.netlify.app. Netlify serves the Flutter build and forwards `/api/` to the backend on Azure Container Apps at https://sahayak-api.wittyground-00d27ea7.malaysiawest.azurecontainerapps.io (Malaysia West, Neon database, Upstash Redis). The Render service at https://sahayak-api-iecz.onrender.com stays as a fallback.
- Backend: Render free tier from [render.yaml](render.yaml) (API and Key Value), with Postgres on Neon free tier, which does not expire. The free API sleeps after 15 idle minutes, so the page pings `/api/health` as soon as it loads to start waking it while Flutter boots.
- Deploys: merging a change under `backend/src`, `backend/pyproject.toml`, `backend/uv.lock`, `backend/Dockerfile` or `backend/alembic.ini` runs [image.yml](.github/workflows/image.yml). It builds `ghcr.io/yashdagar/sahayak-api:<sha>`, rolls Azure onto that image and waits for `/api/health`, then calls Render's deploy hook. Tests and Markdown never redeploy. Azure signs in with OpenID Connect (repository variables `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `AZURE_API_URL`; no Azure password in GitHub), and Render uses the `RENDER_DEPLOY_HOOK` secret. Each target is skipped while its settings are missing. The website redeploys the same way through [web.yml](.github/workflows/web.yml) when `app/lib`, `app/web`, `app/assets`, `app/pubspec.*` or `app/l10n.yaml` change: it builds the Flutter web app, deploys it to Netlify, and checks the page and `/api/health` through the proxy. It needs the `NETLIFY_AUTH_TOKEN` secret and the `NETLIFY_SITE_ID` variable.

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
- `SEED_DEMO_DATA`: `true` in Docker Compose, off everywhere else. Loads `backend/src/sahayak/seed/demo.json` into an empty database.
- `SMS_API_KEY`: sends the application OTP by SMS. Without it, development shows a demo code on screen and production says "SMS key not set".
- `DEMO_OTP`: `true` lets production show the code on screen too when there is no SMS key. The hosted hackathon demo sets it in `render.yaml`; `/api/config` reports it as `features.demo_otp`.

## Architecture

- `app/`: Flutter app for web, Android and iOS. Riverpod state, go_router navigation, and a design system in `lib/core/design` (tokens, type scale, buttons, fields, messages). Light theme, black reserved for the main action, saffron as the single accent.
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

- `main` is protected. Nobody pushes to it directly.
- Every feature gets its own branch, for example `feat/voice` or `fix/otp-timeout`.
- Open a pull request using the template. The title follows `type(scope): summary`, with one `type:` label and at least one `area:` label.
- A pull request can merge only when CI and the PR check pass, and only the maintainer (@yashdagar) merges into `main`.
- Setup, the local check script and the conventions are in [CONTRIBUTING.md](CONTRIBUTING.md). Run `scripts/check.sh` before pushing.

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
