# State machines and corner cases

Every state the user can be in, what they see and hear, and how it is tested. Our users are elderly and new to phones, so no state is silent: each one has a visible animation, a short spoken line, and a next step.

Rules that apply everywhere:

- Every backend step emits an event to the app (see "Event stream"). The UI never waits without showing what it is waiting for.
- Every wait longer than 400 ms shows an animation; longer than 8 s adds a spoken "abhi ho raha hai" style reassurance.
- Every error offers one obvious action (retry, reload, continue) and says it aloud.
- State is checkpointed after every turn, so a crash, reload or app kill resumes at the same question.

## 1. Session (auth)

- `booting` → `restoring` (saved refresh token) → `signedIn` or `signedOut`.
- `signedIn` → `refreshing` (access token expired) → `signedIn`, or `expired` → `signedOut` with "Please log in again".
- `signingIn` → `locked` (423, too many failures): show the wait time.
- `signingIn` → `rateLimited` (429): show "wait a minute", disable the button with a countdown.
- `signingIn` → `offline`: keep the typed values, show the offline banner.

Tests: widget tests for each transition (done for the current auth screens), backend tests for lockout, rate limit, refresh rotation and reuse (done).

## 2. Connectivity

- `online` → `offline`: detected by a failed request or by the 5-second health poll of `/api/health`. Banner: "Internet chala gaya. Wapas aate hi hum aage badhenge." with a Reload button.
- `offline` → `reconnecting` (poll succeeds) → `online`: banner turns green, "Internet wapas aa gaya", queued turns replay automatically.
- `online` → `degraded`: health responds but slower than 3 s; show "Network dheema hai" and keep going.
- Poll only runs while the app is in the foreground, every 5 s while offline and every 30 s while online.

Tests: fake connectivity source and fake clock; offline mid-turn, offline during form submit, reconnect replays the queue exactly once, banner text and button.

## 3. Microphone and audio

Built in `app/lib/features/voice/`. The controller is a pure state machine over a `Microphone` port, so every state is tested with a fake mic and fake time.

- `checking` → `ready` when the mic is already allowed, otherwise `explainPermission`: a card explains why Sahayak needs the mic before the system prompt ever appears.
- `explainPermission` → `requestingPermission` → `ready`, or `denied` (try again), or `blocked` after a second refusal (web: "tap the lock icon by the address"; phone: "turn the mic on in Settings").
- `ready` → `listening` while the button is held. Release → `processing` with the WAV recording.
- `listening` → `tooShort` when released within 400 ms: "keep holding the button while you speak". The audio is dropped.
- `listening` → `noSpeech` after 8 s with no speech, or on release with no speech at all: "Kuch sunai nahi diya, phir se boliye". Speech restarts the 8 s timer.
- `listening` → `processing` by itself after 60 s, so a long answer is never lost.
- `listening` → `interrupted`, and the partial audio is always discarded, never half-used:
  - phone call (the recorder reports an interruption): "That looks like your voice got cut off due to the call." / "Lagta hai call aane se aapki awaaz kat gayi. Call ke baad phir se boliye."
  - leaving the app or locking the screen (lifecycle hide).
  - earphones or Bluetooth mic changed (route change).
  - mic failed to start or stopped with an error.
- `interrupted`, `tooShort`, `noSpeech` → `listening` on the next hold, so the same question can be answered again.
- Next, with the conversation branch: `speaking` (TTS) → `bargedIn` when the user holds the button, stopping speech at once.

Tests: `app/test/voice_controller_test.dart` covers every transition above, including that a call cut never sends audio and that the silence timer cannot fire after an interruption. `app/test/voice_panel_test.dart` drives the real home screen and checks the exact text on screen for permission, listening, call cut, quick tap and silence.

## 4. Conversation turn (agents)

The live conversation runs on the tool pipeline (`backend/src/sahayak/agents/pipeline.py`) and the states in `backend/src/sahayak/agents/flow/`, as specified in `docs/agent-lld.md`. Every turn: normalise (mask any 12-digit number; empty text or speech confidence below 0.6 asks again), one tool call from the model, validation against the state's tools and the field catalog, the state applies it, then the session and events are saved in one commit. There is no rule-based fallback: without a model the turn answers 503 "LLM key not set". The rules engine alone decides eligibility.

- `subject.*`: settles who the session is for before any fact is kept. A new account: "Kya aap apne liye aaye hain?", then the name, read back in Devanagari and Latin letters. A first "nahi" asks again slowly; from the second it asks to spell or type it.
- `welcome.greet` → `intake.ask` ⇄ `intake.readback` → `elig.result` (interim) → `done`. Every fact is read back (at most 3 at a time) and needs a yes before it counts.
- Intake's questions come from the rules of the candidate schemes (`schemes.json` + `eligibility/schemes.py`), and only those that can still change a result are asked. The ration card's eligibility questions belong to its form, not intake.
- `readback`: "haan" commits; "nahi" with one fact re-asks it, with several asks which one is wrong; "nahi, 62 saal" replaces it and reads back again. Anything unclear: "haan ya nahi mein bataiye".
- "Pata nahi": the field is marked unknown, the document that settles it is named, and the next question follows. The result shows that scheme as needing proof.
- Misses: 1st the apology or the model's guarded clarify; 2nd adds an example; 3rd switches to the state's yes/no, numbered or keypad version and mentions family help.
- Overlays: "ruko" → `paused` ("aage" or any answer resumes); help; "band karo" asks first, then `cancelled`; "peeche" re-reads the last fact.

API: `POST /api/conversations` starts one (greeting is event 1). `POST /api/conversations/{id}/turns` takes `{text, stt_confidence?}` and returns the new events. `GET /api/conversations/{id}/events?after=N` replays everything after `seq` N. Conversations are private to their owner (404 for anyone else).

Tests: `backend/tests/test_flow_*.py` (one test per edge case ID), `test_conversation_api.py` and `test_tool_understanding.py`, all with a scripted model.

## 5. Form filling

- `collecting(field i of n)` → `readback` → `confirmed` or `correcting`.
- `filling`: field-by-field animation, each field draws its line and ticks a checkbox as the backend reports `form.field_filled`.
- `reviewing` → `awaitingConsent` ("haan, bhej do") → `submitting` → `otp` → `captcha` → `submitted`.
- `nameMismatch` blocks before filling and explains the fix.
- `portalError` → `printableForm` with a one-visit message.
- `interrupted` (app killed, reload, call) → resumes at `readback`, never submits silently.

Tests: transition tests, animation state tests (each field event ticks exactly one row), consent required before submit, resume after kill.

## 6. OTP

- `requested` → `waiting` (countdown, resend disabled for 30 s).
- Auto-read, only with permission asked up front:
  - Android: SMS User Consent API, one "Allow" tap, then the code fills itself.
  - Web on Chrome Android: WebOTP API.
  - iOS and other web: the field uses one-time-code autofill so the keyboard offers the code.
- `received` → `filled` (animated digits) → `verifying` → `verified`.
- `wrongCode` → retry (max 3), `expired` → resend, `permissionDenied` → manual entry with a large keypad, `smsNeverArrives` → resend then "help from a relative" path.

Tests: fake SMS source for each path, countdown with fake clock, max attempts.

## 7. App lifecycle

- `foreground` → `background`: stop listening, stop speaking, checkpoint.
- `background` → `foreground`: show where we were and repeat the last question.
- App killed mid-flow: restore from checkpoint on next start.
- Low battery or storage full: warn once, keep the flow.

Tests: lifecycle events through a fake binding, checkpoint restore.

## Event stream

- One WebSocket per conversation: `/api/sessions/{id}/events`.
- Envelope: `{ "seq": 42, "type": "form.field_filled", "at": "...", "payload": {...} }`.
- Types: `agent.thinking`, `agent.speaking`, `agent.done`, `stt.partial`, `stt.final`, `stt.low_confidence`, `eligibility.result`, `documents.mismatch`, `form.field_filled`, `form.ready_for_consent`, `otp.requested`, `otp.received`, `portal.error`, `session.checkpointed`, `error`.
- Reconnect sends the last `seq`; the server replays missed events, so the UI never skips a state.

Tests: replay after reconnect, ordering, duplicate suppression.

## Animations

- Lottie JSON files in `app/assets/animations/` for canned states (listening, thinking, form tick, success, offline, call cut), each kept under 30 KB.
- The speaking bubble is drawn in code from live amplitude, not Lottie, so it reacts to the real voice.
- Reduced motion setting respected: animations switch to simple fades.
