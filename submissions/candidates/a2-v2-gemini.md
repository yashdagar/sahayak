Build a mobile-first web app in a 390x844px phone frame using Next.js, TypeScript, and Tailwind CSS. Typing is never required; all interaction works via speech-in and speech-out.

1. Voice & LLM Pipeline
- Use Sarvam Saaras (hi-IN) for STT with automatic fallback to browser Web Speech API, and Sarvam Bulbul for TTS with fallback to speechSynthesis.
- Use an LLM only to extract structured JSON fields from user speech and phrase conversational Hindi responses; never use the LLM to evaluate scheme eligibility.
- Add a Dev Drawer to switch between three seeded personas (eligible widow aged 64; married woman aged 45; smallholder farmer eligible only for PM-KISAN) and toggle simulated failure states.

2. State & Deterministic Rules Engine
- Persist application state in IndexedDB (idb) after every turn: profile (name, age, marital_status, annual_income, land_hectares, aadhaar_last4, bank_account_last4, ifsc), documents, active_task, paused_stack, and application_id. Never store full Aadhaar numbers.
- Implement a pure function evaluateEligibility(profile, rules) over three versioned JSON rule files: up_widow_pension.json, up_old_age_pension.json, and pm_kisan.json.
- Each rule contains field, operator, value, hindi_reason, and source_url. Place all income, age, and land thresholds in thresholds.config.ts with a top comment: // verify against official guideline.

3. Screens & User Journey
- Home / Mic Screen: Large bottom hold-to-talk button, live Hindi transcript captions, spoken greeting, and persona selector.
- Intake & Slot Filling: User speaks freely (e.g., "Pati guzar gaye, koi pension nahi milti"). Extract fields, ask one short Hindi question per missing field, then read back a summary ("Aap 64 saal ki hain, vidhwa hain, zameen nahi hai. Sahi hai?") requiring spoken "haan" before saving to the profile.
- Eligibility Screen: Display scheme cards (Eligible, Ineligible, Missing Proof) and speak the deterministic result and reason aloud.
- Document Scan Screen: Mock Aadhaar Secure QR decode and bank passbook OCR using JSON fixtures. Run Levenshtein fuzzy matching on names (threshold 0.85). If mismatch occurs (e.g., "Kamla" vs "Kamala"), block submission and speak: "Aadhaar mein 'Kamla', passbook mein 'Kamala'. Pehle yeh theek karwana hoga."
- Mock UP SSPY Portal: Render an embedded portal form visibly auto-filled from the confirmed profile. Speak name, age, and last 4 bank digits, and submit only on spoken "haan, bhej do". Show a simulated Android SMS consent sheet where Sahayak instructs aloud to tap "Allow" to autofill the 6-digit OTP, plus a relative-help toggle. Render a 5-character CAPTCHA spoken character-by-character alongside a large character keypad.
- Status & Grievance Screen: Saying "pension kab aayegi?" opens a mock tracking timeline (UP-SSPY-2026-88412) and generates a spoken and downloadable Hindi grievance letter if stalled.

4. Interrupts & Failure States
- Global voice commands: "ruko" pauses and checkpoints state; "pehle ration card" pushes current task to paused_stack; "wapas" pops and resumes.
- Low STT confidence (<0.7): never guess; speak "Saaf sunai nahi diya, kripya phir se bolein."
- Portal API timeout/error: generate a pre-filled downloadable PDF summary and speak "Portal abhi kaam nahi kar raha, yeh bhara hua form nazdiki Jan Seva Kendra par dikhayein."

5. Acceptance Criteria
- Completing the full widow pension flow requires zero keyboard input.
- Name similarity below 0.85 disables the submit button and triggers the Hindi mismatch warning.
- Saying "ruko" then "wapas" restores exact screen and slot state from IndexedDB.
