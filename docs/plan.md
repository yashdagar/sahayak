# Sahayak Round 2 build plan

Deadline: 30 Nov 2026, 11:59 pm. One submission per team, final once verified.

## Round 2 rules (from the dashboard)

- Public GitHub repo with `docker-compose.yml`; `docker compose up` must open the app on a published port, not a default page.
- Starts and shows its main screen with no `.env` and no secret keys. A feature that needs a key shows "key not set".
- `.env.example` lists every variable with placeholder values.
- About 300+ lines of our own code written during the hackathon.
- YouTube demo, public or unlisted, 3 minutes or less, showing the product working.
- Pitch deck PDF, at most 30 pages and 10 MB, text is what gets read: problem and solution, users and market size, dependencies with cost and availability risks, launch plan.
- Optional live link, small bonus, must match the repo and stay up until 2 Dec.

## Stack

- App: Flutter 3.50 (web for the showcase, Android for judges, iOS supported). Riverpod, go_router, Lottie for state animations.
- Backend: FastAPI on Python 3.12 with uv. Postgres via SQLAlchemy async.
- Auth: our own email and password auth (argon2, JWT access tokens, rotating refresh tokens, lockout, rate limiting, security headers).
- Agents: our own small orchestrator in Python with specialised agents (intake, eligibility, documents, application, tracking) sharing one session state.
- Memory: Mem0 for long-term user memory across sessions. Off without a key.
- Speech: Sarvam (Saaras STT, Bulbul TTS) and the platform speech engines, benchmarked against each other on latency, word error rate on Hindi samples, cost and code complexity. The winner becomes the default; the other is the fallback.
- Realtime: one WebSocket per conversation streaming typed events so the app animates every backend state.
- Deploy: Docker Compose locally; Netlify for the web showcase, backend on a container host.

## Phases

1. Initial repository (this commit): auth backend, Flutter auth screens and design system, Docker Compose, CI, docs.
2. feat/connectivity: health polling, offline banner, reconnect replay.
3. feat/voice: audio session, mic permission, interruptions, Sarvam and platform STT/TTS, benchmark.
4. feat/conversation: event stream, agent orchestrator, rules engine, speaking bubble.
5. feat/form-fill: form animation, consent, OTP with auto-read, CAPTCHA, printable fallback.
6. feat/memory: Mem0 integration.
7. feat/deploy: Netlify web, hosted backend, live link.
8. content: demo script, video, deck.

Each phase is a branch and a pull request; see the workflow in the README.

## Tests

The full map of states, corner cases and the tests that cover them is in [state-machines.md](state-machines.md).

- Backend: pytest (unit and API through httpx ASGI transport), ruff, mypy strict.
- App: flutter test (unit and widget, fakes at the network, storage, audio and clock boundaries), dart format, flutter analyze.
- Container: `docker compose up --wait` with no `.env`, then probes on port 3000.
- Manual: real microphone check in Chrome and on Android for voice changes (label `needs: demo-check`).
