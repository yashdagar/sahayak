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

- `waitingForUser` → `userSpeaking` → `transcribing` → `understanding` (intake agent) → `deciding` (eligibility agent) → `speaking` → `waitingForUser`.
- Speaking bubble: animated waveform driven by the live TTS amplitude, so lines grow with pitch and loudness.
- Failure branches:
  - `lowConfidence` (STT confidence below 0.6): re-ask; after 2 misses switch to yes/no questions.
  - `sttFailed`: switch provider (Sarvam ↔ browser or on-device) and say so only if both fail.
  - `ttsFailed`: show the reply as large text with an icon, keep going.
  - `llmTimeout` or no key: fall back to the deterministic parser and rules, never to a guess.
  - `userUnknown` ("pata nahi"): mark the field unknown and name the document that settles it.
  - `commands`: "ruko" pauses, "wapas" resumes the same question, "pehle ration card" switches task and returns.

Tests: pure state machine tests for every transition, plus agent tests with a fake LLM and fake STT/TTS.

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
