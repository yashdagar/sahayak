<div align="center">

<img src="app/assets/illustrations/welcome.jpg" alt="An elderly woman speaks into her phone and a filled form appears" width="360">

# Sahayak

**Speak. We fill the form.**
बोलिए, फ़ॉर्म हम भरेंगे।

A voice-first assistant that helps people who cannot read find the welfare schemes they qualify for and apply for them, just by talking, in Hindi, Awadhi or Bhojpuri.

<a href="https://sahayak-voice.netlify.app"><img alt="Open the live app" src="https://img.shields.io/badge/OPEN_THE_LIVE_APP-0B0B0C?style=for-the-badge&logo=googlechrome&logoColor=E8A33D"></a>
<a href="docs/showcase.md"><img alt="App showcase" src="https://img.shields.io/badge/APP_SHOWCASE-E8A33D?style=for-the-badge&logoColor=0B0B0C"></a>
<a href="docs/design-system.md"><img alt="Design system" src="https://img.shields.io/badge/DESIGN_SYSTEM-5E5D63?style=for-the-badge"></a>
<a href="#run-it-locally"><img alt="Run it locally" src="https://img.shields.io/badge/RUN_IT_IN_ONE_COMMAND-1F7A4D?style=for-the-badge&logo=docker&logoColor=white"></a>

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

[Problem](#the-problem) · [How it works](#what-sahayak-does) · [Run](#run-it-locally) · [Showcase](#showcase) · [Schemes](#schemes-today) · [Trust](#trust-and-safety) · [Mock portals](#the-mock-government-portals) · [Architecture](#architecture) · [Design](#design) · [Hackathon](#hackathon-checklist) · [Docs](#docs)

</div>

## The problem

Eligible rural Indians miss welfare benefits because they cannot complete the application. In J-PAL's randomised study of Delhi's widow pension, under 1% of eligible women completed the form unaided; information alone helped only literate women, while help filling the form raised applications by 41%.

Today they pay an agent or lose a day's wage at a form-filling centre, and one silent error, like a name spelled differently on Aadhaar and the ration card, causes a rejection months later.

## What Sahayak does

1. **Listens.** The user describes their life in their own words: "Pati guzar gaye, koi pension nahi milti."
2. **Asks, one thing at a time.** Age, land, income, then reads it all back for a simple "haan".
3. **Finds schemes on its own.** Fixed rules copied from official criteria decide eligibility, never an AI guess, even when the user names no scheme.
4. **Answers questions anywhere.** After a scheme is found, the person can ask how much it pays, which papers, where to go, what happens next, or what to do if someone asks for money, even in the middle of the form. Sahayak answers from a written pack for that scheme and goes back to its question.
5. **Takes the papers first.** Aadhaar, passbook, certificates, photo and affidavit are taken as a photo or a file, one by one. Names and numbers come from the papers, not speech, and a mismatch is caught before applying.
6. **Fills the form in front of them.** Every field animates in with a tick, each spoken answer is read back before it is saved, and nothing is sent without "haan, bhej do".
7. **Files it, and the person types the CAPTCHA.** The portal's picture is shown in the app. Sahayak never solves it.
8. **Tracks and follows up.** "Pension kab aayegi?" gets a spoken status, an acknowledgement or certificate PDF in the person's language, and a stuck case gets a drafted complaint letter.
9. **Remembers, and forgets on request.** With a Mem0 key it remembers what was applied for. "Sab mita do" deletes everything.

The user is never left guessing: every step the backend takes shows up as an animation and a spoken line, including lost internet, a phone call cutting the mic, or a slow network. See [docs/state-machines.md](docs/state-machines.md).

## Why voice first

The blocker is literacy, the exact skill every form demands. A translated screen still asks the user to read, and dialect speakers explain their lives in speech, not form fields. Without voice, our users cannot use it.

## Showcase

The screens live on their own pages, so this page stays about how it works.

- [App showcase](docs/showcase.md): one application from the first word to the complaint letter, with the screens at each step.
- [Every screen](docs/screens.md): the full gallery in English and Hindi, plus the website.
- [Design system](docs/design-system.md): colour, type, icons, illustrations, animation.

## Schemes today

Eligibility is decided by fixed rules, written from the official criteria and tested. Each scheme also has a written answer pack in Hindi and English, so questions about it get a real answer.

- **UP Widow Pension:** a woman whose husband has died, at least 18, yearly family income at most Rs 2,00,000, no other government pension. Paid monthly to the bank account. Papers: Aadhaar copy, passbook first page, age certificate, income certificate, husband's death certificate, a photo and the no-other-pension affidavit.
- **UP Old Age Pension:** 60 or older, yearly family income at most Rs 46,080 in a village or Rs 56,460 in a town, no other government pension. Rs 1,000 a month to the bank account. Only one of the widow and old age pensions at a time.
- **PM-KISAN:** farm families with cultivable land in their name, excluding families that pay income tax or have a government employee. Rs 6,000 a year in three instalments.
- **UP income certificate:** the paper the pensions ask for first. Sahayak fills the e-District application and tracks it to "Certificate ready".
- **UP ration card:** the household form, with the exclusion rules checked before it is filed.

Questions Sahayak answers for the two pensions include the amount, the income limit, the age limit, residence, the bank account, fees and bribes, status, what to do if rejected, when the pension stops, who can help and what the affidavit is.

## Trust and safety

- **Nothing is sent without "haan, bhej do".** The consent is spoken, and the send button waits for it.
- **No Aadhaar number is ever stored.** It is not in an event, a log, a prompt, a database row or a test. A person shows an Aadhaar copy as a picture, and the number is asked at the portal or the office.
- **A CAPTCHA is never solved by us.** The picture goes to the person, the letters they type are read by code, and they never reach the model or a log.
- **Eligibility is rules, not model guesses.** The model understands what was said. It does not decide who qualifies.
- **Numbers in answers come from the written packs.** A reply that states a figure the pack does not contain is rejected.
- **Applying is free.** If someone asks about paying to pass a form, the pension answers say it is free and offer to write a complaint.
- **Everything is marked as a demo.** Receipts, certificates and the mock portals say that nothing goes to a government office.

## Design

One light, warm theme: ink for the main action, saffron as the single accent, a hand-drawn icon set, illustrations and fifteen Lottie scenes. The same tokens will carry into the pitch deck.

<p align="center">
<img src="docs/design/palette.png" width="640">
</p>

<p align="center">
<a href="docs/design-system.md"><img alt="Open the design system" src="https://img.shields.io/badge/OPEN_THE_DESIGN_SYSTEM-0B0B0C?style=for-the-badge"></a>
</p>

## Status

- **Done:** accounts and security, the design system, every app screen, voice conversation in Hindi and English, eligibility rules, spoken and typed form filling with read-back before saving, scheme packs and questions answered anywhere, document upload by photo or file with mismatch checks, the mock government portals with a CAPTCHA the person types, filing and status tracking, acknowledgement, certificate, printable form and complaint PDFs in the person's language, Mem0 memory and delete-everything, the landing and invite pages, Docker Compose, CI, live site.
- **Demo shortcuts:** documents are read by a demo reader, not OCR, and the government portals are mocks. Nothing is sent to a real office. Real portals need the department's written approval, see [docs/gov-integrations.md](docs/gov-integrations.md).
- **Not built yet:** photo OCR with a real provider, and the state cards as plain text files. The full backlog is [issue #20](https://github.com/yashdagar/sahayak/issues/20).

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

To walk the whole story with the demo account:

1. Log in and say or type that your husband has died and you get no pension.
2. Confirm the details Sahayak reads back, then choose the widow pension.
3. Give each paper with Take a photo, Choose a file or Use a sample. Any picture works in the demo. A file named `wrong` shows the mismatch question.
4. Answer the form, then say yes to send. The portal's CAPTCHA picture appears and you type the letters.
5. Open the receipt, download the acknowledgement in English or Hindi, and write a complaint letter.

Voice needs a Sarvam key and understanding needs a Groq or Gemini key, see [Configuration](#configuration). Without them you can still type every answer.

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
- `PORTAL_MODE`: `mockgov` (the Compose default) files applications on the mock government portals, `mock` only simulates the timeline.
- `COLLECT_DOCUMENTS`: `true` in Compose. Asks for the papers before the form.
- `MEM0_API_KEY`: turns on Mem0 memory. Without it nothing is remembered between sessions.
- `APISETU_CLIENT_ID`, `APISETU_API_KEY`: credentials for the API Setu certificate adapter. Off without them.

## Architecture

- `app/`: Flutter app for web, Android and iOS. Riverpod state, go_router navigation, and a design system in `lib/core/design` (tokens, type scale, buttons, fields, messages). Light theme, black reserved for the main action, saffron as the single accent. See [docs/design-system.md](docs/design-system.md).
- `backend/`: FastAPI service in Python 3.12, managed with uv. Data model, multi-person accounts and the form catalog: [docs/data-model.md](docs/data-model.md). Agent skeleton: [docs/agents.md](docs/agents.md).
- `docker-compose.yml`: Postgres (users, conversations, applications), Redis (sessions, rate limits, idempotency, CAPTCHA tokens), the API, and nginx serving the Flutter web build on port 3000 with `/api` proxied to the backend.

Inside `backend/src/sahayak`:

- `agents/`: the state machine, its states, the tools the model may call, the guards and the Hindi and English line templates.
- `eligibility/` and `schemes/`: the fixed rules and the scheme catalogue.
- `knowledge/`: the written answer pack for each scheme and the retrieval of the right section.
- `documents/`: paper types, the demo reader, name matching, mismatch checks and the upload route.
- `forms/`: the form catalog and the filling flow.
- `portal/`: the adapter that files and tracks applications, the status and document routes, and the PDFs.
- `mockgov/`: the simulated government sites, see below.
- `memory/`: Mem0, off without a key.

## The mock government portals

A simulated copy of the government sites the flow files with and tracks, served by the API under `/api/mockgov`: API Setu eDistrict certificates, the SSPY pension portal, the e-District income certificate form and NFSA ration card tracking. It uses the same paths, the real form control names, a CAPTCHA and an OTP, so the flow behaves as it will against a real portal. Open `/api/mockgov/` for a page of links. Details and every path: [docs/mock-gov.md](docs/mock-gov.md). Which real portals have APIs and which need approval: [docs/gov-integrations.md](docs/gov-integrations.md).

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
- At the time of writing: 334 backend tests and 100 app tests, all scripted fakes, no real model, SMS or portal.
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

- [docs/showcase.md](docs/showcase.md): one application from the first word to the complaint letter, with the screens.
- [docs/screens.md](docs/screens.md): every screen, English and Hindi.
- [docs/mock-gov.md](docs/mock-gov.md): the simulated government portals and how the flow uses them.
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
