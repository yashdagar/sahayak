You are writing a hackathon submission: Activity 2 of Round 1 of "India Runs on Voice" (Scaler x Wispr Flow), Civic Services track.

BRIEF (verbatim): "Turn your Activity 1 idea into a prompt an AI app builder could use to create a working prototype." An AI check grades it. Assume a hard limit of 500 words.

How it will be graded (weights): C1 Buildable by an AI app builder (x3): stack, every screen, data model/state, which APIs are real and which are mocked with fixtures, testable acceptance criteria; a builder could start without asking a question. C2 Faithful to the Activity 1 idea and voice-first (x2): every core step appears, speech in and speech out are primary, typing never required. C3 Scoped to a prototype (x1): one demo journey, 3 schemes, seeded personas, integrations mocked or with fallback. C4 Unambiguous (x1): concrete values, field names, utterances, state transitions. C5 Failure states (x1): specific failures with the exact spoken recovery.

FIXED DECISIONS
- Mobile-first web app in a phone frame (Next.js + TypeScript + Tailwind). STT: Sarvam Saaras (hi-IN), fallback browser Web Speech API. TTS: Sarvam Bulbul, fallback speechSynthesis. LLM only for extracting fields and phrasing replies, never for eligibility. State in IndexedDB, on-device; never store a full Aadhaar number.
- Rules engine: pure function over JSON rule files for UP widow pension, UP old-age pension, PM-KISAN; each rule has field, operator, value, Hindi reason, source_url; thresholds in one config marked "verify against official guideline".
- Documents: Aadhaar Secure QR decode and passbook OCR, both mocked with fixture JSON; fuzzy name match threshold 0.85 blocks submission on mismatch ("Kamla" vs "Kamala").
- Mock of the UP SSPY widow pension portal form inside the app, filled visibly; readback of name, age, account last 4 digits; submit only on "haan, bhej do"; simulated OTP SMS with one "Allow" consent sheet (Sahayak says aloud which button to tap), relative fallback; 5-character text CAPTCHA spoken character by character with a large keypad; portal error produces a filled PDF for one service-centre visit.
- "ruko" pauses, "pehle ration card" switches, "wapas" resumes; state checkpointed every turn.
- Status check with mock timeline and a Hindi grievance draft with the application ID.
- Seed personas: eligible widow 64; married woman 45 not eligible; farmer eligible only for PM-KISAN.

ACTIVITY 1 (the idea, for fidelity):
<<<
{a1}
>>>

Write the prompt addressed to the AI app builder. Use short labelled sections and numbered steps. No persona names, no marketing language, no em dashes. Output only the prompt, 420-490 words.
