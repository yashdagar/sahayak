<div align="center">

<img src="docs/readme/hero.webp" alt="Sahayak: You speak. We fill the form. An elderly woman speaks into her phone and her widow pension form is ready." width="100%">

<br>

<a href="https://sahayak-voice.netlify.app"><img src="docs/readme/open.webp" alt="Open Sahayak" width="220"></a>

**[Live app](https://sahayak-voice.netlify.app)** · **[Demo video](#demo-video)** · **[Pitch deck (PDF)](submissions/sahayak-pitch-deck.pdf)** · **[Run it in one command](#run-it-locally)**

![Flutter](https://img.shields.io/badge/Flutter-3.50-02569B?logo=flutter&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688?logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker_Compose-ready-2496ED?logo=docker&logoColor=white)
![Sarvam](https://img.shields.io/badge/Voice-Sarvam_AI-111111)

</div>

Sahayak is a voice agent for people who cannot read the form. A widow in a village in Uttar Pradesh tells it her situation in Hindi, Awadhi or Bhojpuri. It finds the pension she qualifies for, asks one simple question at a time, fills the government form in front of her, and sends nothing until she says "haan, bhej do".

Built for **India Runs on Voice**, the Scaler x Wispr Flow hackathon, in the Civic services track.

## Round 2 submission

Everything the round asks for, and where to find it.

- **Live link:** [sahayak-voice.netlify.app](https://sahayak-voice.netlify.app). It runs the same code as this repo and stays up until 2 Dec.
- **Demo video:** [three minutes or less](#demo-video), showing the product working.
- **Pitch deck:** [submissions/sahayak-pitch-deck.pdf](submissions/sahayak-pitch-deck.pdf), 21 pages and about 6 MB, inside the 10 MB limit. It covers the problem and solution, users and market size, dependencies with cost and failure plans, and the launch plan.
- **Codebase with Docker:** `docker compose up --build` opens the app at http://localhost:3000 (see [Run it locally](#run-it-locally)).
- **No keys needed:** it starts with no `.env` file. Features that need a key say "key not set", and every answer can still be typed.
- **Every variable listed:** [.env.example](.env.example), with placeholder values.
- **Our own code:** the whole app and backend were written during the hackathon, far beyond 300 lines.

## The problem

<img src="docs/readme/problem.webp" alt="An elderly woman holds a form she cannot read at a government counter. Under 1% of eligible widows finished the form alone; about 70% could not read it; help filling it raised applications by 41%." width="100%">

Millions of elderly, widowed and low-literacy people in India are eligible for a pension on paper and missing from it in practice. The scheme money exists. The application form is what stops them.

- **It needs reading and writing.** Father's name in Hindi, the date of a husband's death, an IFSC code, a bank account number. Each field is a test they cannot pass alone.
- **Every attempt costs a day's wage.** A trip to the Common Service Centre or the tehsil, and a fee to someone who types for them.
- **One silent mistake sinks it.** A name spelled one way on Aadhaar and another on the passbook gets the form rejected months later, with no reason given.

In J-PAL's study of Delhi's widow pension, information alone helped only literate women. Sitting with them and helping fill the form raised applications by 41%. Sahayak is that helper, on their own phone.

## How it works

<img src="docs/readme/how.webp" alt="Three app screens: Sahayak asking about family income, the full form read back before sending, and the submitted application with its status timeline." width="100%">

1. **She talks.** "Pati guzar gaye, koi pension nahi milti." Sahayak listens in Hindi or English and speaks back in a calm voice. Typing always works too.
2. **It asks one thing at a time.** Age, village, family income. Each answer is shown and read back, and saved only after her "haan".
3. **Official rules decide.** The scheme criteria are written as code, so the answer is never an AI's guess, and the reason is said out loud.
4. **It takes the papers.** Aadhaar copy, passbook, certificates and a photo, one by one. Names and numbers come from the papers, not from speech, and a mismatch is caught before applying.
5. **The form fills in front of her.** Every field ticks in as it is filled, then the whole form is read back.
6. **Nothing is sent without "haan, bhej do".** She types the portal's CAPTCHA herself. Sahayak never solves one.
7. **She can follow it.** An application number read aloud, a status timeline, an acknowledgement PDF in her language, and a complaint letter if it gets stuck.

## See it working

Real screens from the live app, with a made-up applicant. The full walk-through is in [docs/showcase.md](docs/showcase.md), and every screen in English and Hindi is in [docs/screens.md](docs/screens.md).

### Sign up by voice

<img src="docs/readme/signup.webp" alt="Choosing a language, the welcome screen and creating an account by voice." width="100%">

Pick Hindi or English by voice or tap. Name, email and password are spoken and read back before they are saved.

### One question at a time

<img src="docs/readme/talk.webp" alt="Sahayak greeting the applicant, asking about family income, and offering the UP Widow Pension." width="100%">

Sahayak asks, she answers, and every answer shows up below the chat for her to confirm. When the rules say she qualifies, it offers the scheme and explains it.

### Papers and the form

<img src="docs/readme/form.webp" alt="Sahayak asking for the income certificate, the form being filled, and the full form read back before submitting." width="100%">

The papers the portal needs come first, then the form fills field by field. She can ask about the pension at any point, even in the middle of the form, and Sahayak goes back to its question afterwards.

### After sending

<img src="docs/readme/after.webp" alt="The submitted application with its timeline, choosing what went wrong, and a drafted complaint letter." width="100%">

An application number, a status timeline, and an acknowledgement PDF to download or print. If the money does not come, Sahayak writes the complaint letter.

### In Hindi

<img src="docs/readme/hindi.webp" alt="The welcome screen, sign up and the submitted application, all in Hindi." width="100%">

Every screen, every spoken line and every PDF also exists in Hindi. The language can be changed at any time.

## Demo video

Coming soon: the three-minute walk-through will be linked here.

## Schemes it handles today

Eligibility is decided by fixed rules written from the official criteria, with tests. Each scheme also has a written answer pack in Hindi and English, so questions about it get a real answer.

- **UP Widow Pension:** for a woman whose husband has died, at least 18, with yearly family income up to Rs 2,00,000 and no other government pension. Paid monthly to the bank account.
- **UP Old Age Pension:** for people 60 or older, with yearly family income up to Rs 46,080 in a village or Rs 56,460 in a town. Rs 1,000 a month to the bank account. Only one of the two pensions at a time.
- **PM-KISAN:** for farm families with cultivable land in their name. Rs 6,000 a year in three instalments.
- **UP income certificate:** the paper the pensions ask for first, filed on e-District and tracked to "Certificate ready".
- **UP ration card:** the household form, with the exclusion rules checked before it is filed.

## Trust and safety

- **Nothing is sent without "haan, bhej do".** The consent is spoken, and the send button waits for it.
- **No Aadhaar number is ever stored.** It is not in an event, a log, a prompt, a database row or a test.
- **The AI never decides.** The language model understands what was said and picks one action from a short allowed list. Our code checks every value, applies the official rules and saves facts only after a "haan".
- **A CAPTCHA is never solved by us.** The person types it, and the letters never reach the model or a log.
- **Numbers in answers come from the written packs.** A reply that states a figure the pack does not contain is rejected.
- **Applying is free.** If someone asks about paying to pass a form, Sahayak says it is free and offers to write a complaint.
- **Everything is marked as a demo.** Receipts, certificates and the mock portals say that nothing goes to a government office.

## Run it locally

```bash
docker compose up --build
```

Open http://localhost:3000. No `.env` file or API keys are needed. The first build compiles the Flutter web app and takes a few minutes.

Log in with `kamla@example.com` and `Gaon2026pension`, then:

1. Say or type that your husband has died and you get no pension.
2. Confirm the details Sahayak reads back, then choose the widow pension.
3. Give each paper with Take a photo, Choose a file or Use a sample. Any picture works in the demo, and a file named `wrong` shows the mismatch question.
4. Answer the form, then say yes to send. The portal's CAPTCHA picture appears and you type the letters.
5. Open the receipt, download the acknowledgement in English or Hindi, and write a complaint letter.

Voice needs a Sarvam key and understanding needs a Groq or Gemini key (see Configuration below). Without them you can still type every answer. `docker compose down -v` wipes the volumes so the demo data seeds again.

<details>
<summary><b>Configuration</b></summary>

<br>

Copy `.env.example` to `.env` to change anything. Every variable is optional.

- `JWT_SECRET`: signing key for access tokens. A random one is generated per start when unset.
- `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`: credentials for the bundled Postgres.
- `CORS_ORIGINS`: comma-separated origins allowed to call the API directly.
- `SARVAM_API_KEY`: Sarvam speech-to-text and text-to-speech.
- `GROQ_API_KEY`, `GEMINI_API_KEY`: the language model that understands each answer. Either key turns it on.
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM`: email for the forgot-password link.
- `APP_URL`: the site the reset link opens.
- `SEED_DEMO_DATA`: `true` in Docker Compose. Loads the demo accounts into an empty database.
- `PORTAL_MODE`: `mockgov` files on the mock government portals, `mock` only simulates the timeline.
- `COLLECT_DOCUMENTS`: `true` in Compose. Asks for the papers before the form.
- `MEM0_API_KEY`: Mem0 memory between sessions.
- `APISETU_CLIENT_ID`, `APISETU_API_KEY`: the API Setu certificate adapter.

</details>

<details>
<summary><b>Architecture</b></summary>

<br>

- `app/`: the Flutter app for web, Android and iOS, with Riverpod state, go_router navigation and a design system in `lib/core/design`. See [docs/design-system.md](docs/design-system.md).
- `backend/`: a FastAPI service in Python 3.12, managed with uv. See [docs/data-model.md](docs/data-model.md) and [docs/agents.md](docs/agents.md).
- `docker-compose.yml`: Postgres, Redis, the API, and nginx serving the Flutter web build on port 3000 with `/api` proxied to the backend.

Inside `backend/src/sahayak`:

- `agents/`: the state machine, its states, the tools the model may call, the guards and the Hindi and English line templates.
- `eligibility/` and `schemes/`: the fixed rules and the scheme catalogue.
- `knowledge/`: the written answer pack for each scheme.
- `documents/`: paper types, the demo reader, name matching and mismatch checks.
- `forms/`: the form catalog and the filling flow.
- `portal/`: filing and tracking, the status routes and the PDFs.
- `mockgov/`: simulated copies of the government portals, with the real page names, form control names and a CAPTCHA. See [docs/mock-gov.md](docs/mock-gov.md).
- `memory/`: Mem0, off without a key.

</details>

<details>
<summary><b>Security</b></summary>

<br>

- Passwords hashed with Argon2id, with a policy that rejects short, common or email-based passwords.
- 15-minute access tokens and 14-day refresh tokens that rotate on every use. Reusing an old refresh token signs out the whole session.
- Account lockout after repeated failed logins, and the same error for unknown emails and wrong passwords.
- Rate limits per client on every route, kept in Redis.
- Request size limits, strict CORS and security headers on every response.
- Every mutating call needs an `Idempotency-Key`, so a retry never does the work twice.
- One JSON log line per request. Bodies, tokens and query strings are never logged.

</details>

<details>
<summary><b>Quality and workflow</b></summary>

<br>

- Backend: pytest, ruff and mypy strict. App: flutter test, flutter analyze and dart format.
- 350+ backend tests and 100+ app tests, all on scripted fakes, with no real model, SMS or portal.
- CI runs all of them, plus `docker compose up` with no `.env`, on every pull request.
- Every change gets its own branch and pull request, and CI must pass before merging. See [CONTRIBUTING.md](CONTRIBUTING.md). Run `scripts/check.sh` before pushing.

</details>

<details>
<summary><b>Hosting</b></summary>

<br>

- Web: Netlify serves the landing page at `/` and the Flutter build at `/app/`, and forwards `/api/` to the backend.
- Backend: Azure Container Apps with Neon Postgres and Upstash Redis. Render is set up as a fallback.
- Merging a backend change builds `ghcr.io/yashdagar/sahayak-api` and rolls Azure onto it, then waits for `/api/health`.

</details>

## Status

- **Done:** accounts and security, every app screen, voice conversation in Hindi and English, eligibility rules, spoken and typed form filling with read-back, scheme answer packs, document upload with mismatch checks, the mock government portals, filing and tracking, PDFs in the person's language, Mem0 memory and delete-everything, the landing page, Docker Compose, CI and the live site.
- **Demo shortcuts:** documents are read by a demo reader, not OCR, and the government portals are mocks. Nothing is sent to a real office. Real filing needs the department's written approval, see [docs/gov-integrations.md](docs/gov-integrations.md).
- **Next:** photo OCR and form fields checked with officials. The backlog is [issue #20](https://github.com/yashdagar/sahayak/issues/20).

## Docs

- [docs/showcase.md](docs/showcase.md): one application from the first word to the complaint letter.
- [docs/screens.md](docs/screens.md): every screen, in English and Hindi.
- [docs/design-system.md](docs/design-system.md): colour, type, icons, illustrations and animation.
- [docs/mock-gov.md](docs/mock-gov.md) and [docs/gov-integrations.md](docs/gov-integrations.md): the mock portals, and the path to real ones.
- [docs/state-machines.md](docs/state-machines.md): every state and corner case, and the tests that cover them.
- [docs/agents.md](docs/agents.md), [docs/agent-lld.md](docs/agent-lld.md) and [docs/events.md](docs/events.md): the agents and the events they stream.
- [docs/plan.md](docs/plan.md): the Round 2 rules and the build plan.

<br>

<div align="center">

Made with ❤️ by [Yash](https://www.linkedin.com/in/yoursyash/) and [Ansh](https://www.linkedin.com/in/anshagrawall/)

![Profile views](https://komarev.com/ghpvc/?username=yashdagar&label=Profile%20views&color=0B0B0C&style=flat)

</div>
