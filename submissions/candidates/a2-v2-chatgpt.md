Build Prompt: Sahayak

Build a mobile-first, voice-first Hindi welfare application called Sahayak using Next.js, TypeScript and Tailwind CSS. Render it inside a realistic Android phone frame. Target non-literate rural Uttar Pradesh residents. Every interaction must work through speech. Typing must never be required.

1. Stack and Integrations
- Frontend: Next.js, TypeScript, Tailwind CSS.
- STT: Real Sarvam Saaras API (hi-IN), falling back to browser Web Speech API.
- TTS: Real Sarvam Bulbul API, falling back to browser speechSynthesis.
- Use an LLM only to extract structured fields from transcripts and phrase Hindi responses. Never use it for eligibility decisions.
- Persist profiles and conversation checkpoints in on-device IndexedDB. Never store a full Aadhaar number.
- Mock Aadhaar Secure QR decoding, passbook OCR, OTP delivery, portal submission and status tracking using deterministic fixture JSON. No real government submission.

2. Screens
- Home: Large hold-to-talk button, spoken welcome and three scheme options. Display microphone and listening states clearly.
- Conversation: Show live transcript, extracted fields and spoken questions. Ask one question per missing field.
- Eligibility: Display and speak results for all three schemes, with reasons and missing proofs.
- Documents: Show masked Aadhaar details, passbook extraction and name comparison.
- Application: Embed a visibly simulated UP SSPY widow pension portal form, populated from confirmed profile data.
- Tracking: Show mock application timeline and grievance draft.
Use large buttons, high contrast, minimal text and Hindi labels.

3. Core Journey
- Intake: Start recording on hold-to-talk. Accept "Pati guzar gaye, koi pension nahi milti". Extract marital status, age, income, land ownership and household details.
- Slot filling: Ask one short spoken question for each missing field. Re-ask whenever STT confidence is below 0.80. Never guess. Read back: "Aap 64 saal ki hain, vidhwa hain, zameen nahi hai. Sahi hai?" Accept "haan" or spoken corrections. Save confirmed fields for reuse.
- Eligibility: Implement a pure deterministic rules engine reading separate JSON files for UP widow pension, UP old-age pension and PM-KISAN. Each rule contains field, operator, value, Hindi reason and source_url. Keep thresholds in one configuration marked "verify against official guideline". Return eligible, not eligible or missing proof.
- Documents: Decode mocked Aadhaar QR and passbook OCR fixtures. Compare names using fuzzy matching. At similarity below 0.85, block submission and speak: "Aadhaar mein Kamla, passbook mein Kamala. Pehle yeh theek karwana hoga."
- Control: "ruko" pauses, "pehle ration card" switches tasks, "wapas" resumes. Checkpoint state after every turn.
- Submission: Read back name, age and bank account last four digits. Submit only after "haan, bhej do". Simulate one OTP consent sheet labelled Allow. Speak which button to tap. Provide relative-assisted fallback. Speak the five-character CAPTCHA character by character and provide a large keypad. On portal failure, generate a filled PDF for one service-centre visit.
- Tracking: Support "pension kab aayegi?" Show a mock timeline and generate a Hindi grievance draft containing the application ID.

4. Seed Data
Include three test personas: eligible widow aged 64, married woman aged 45 who is ineligible, and farmer eligible only for PM-KISAN. Include deterministic document fixtures and application IDs.

5. Acceptance Criteria
- Complete the widow journey from speech intake to simulated submission without typing.
- Correctly distinguish all three eligibility outcomes.
- Block submission on name mismatch.
- Require explicit spoken submission confirmation.
- Verify OTP consent, CAPTCHA assistance and portal-failure PDF paths.
- Pause, switch tasks and resume without losing state.
- Generate a trackable application timeline and grievance.
- Every error has a spoken Hindi recovery instruction.

Build the complete working prototype with seeded fixtures, functional navigation and testable state transitions. Do not leave placeholder buttons or require additional clarification.
