Build a prototype of Sahayak, a voice-only assistant helping non-literate adults in rural Uttar Pradesh find and apply for welfare pensions. The user never types or reads. They hold one button, speak Hindi or Awadhi, and hear every reply.

STACK
- Next.js + TypeScript + Tailwind in a phone frame.
- STT: Sarvam Saaras (hi-IN); fallback Web Speech API. TTS: Sarvam Bulbul; fallback speechSynthesis.
- LLM (JSON mode) only extracts fields and phrases replies, never decides eligibility.
- State in IndexedDB on the device. Store only Aadhaar last 4 digits.

SCREENS
1. Talk: large hold-to-talk button, last reply in large text.
2. Profile: confirmed fields (name, age, gender, marital_status, annual_income, land_acres, district, bank_last4), each tagged with its source.
3. Schemes: card per scheme with eligible / not_eligible / missing_proof and the Hindi reason.
4. Mock Portal: replica of the UP SSPY widow pension form (name, husband name, DOB, address, income, account, IFSC, 5-character CAPTCHA, OTP, Submit), filled field by field.
5. Status: application ID, timeline, grievance draft.

FLOW
1. User: "Pati guzar gaye, koi pension nahi milti." Extract marital_status=widow.
2. Ask one question per missing field, then read back: "Aap 64 saal ki hain, vidhwa hain, zameen nahi hai. Sahi hai?" "Haan" confirms; anything else corrects the named field.
3. evaluate(profile, rules) over JSON rules for UP widow pension, UP old-age pension, PM-KISAN. Each rule: field, operator, value, reason_hi, source_url. Thresholds in one config marked "verify against official guideline".
4. "Pension ke liye apply karo": take name and numbers from documents only. Mock Aadhaar QR decode and passbook OCR with fixture JSON. Name similarity below 0.85 speaks "Aadhaar mein 'Kamla', ration card mein 'Kamala'. Pehle yeh theek karwana hoga." and blocks submission.
5. "ruko" pauses, "pehle ration card" switches, "wapas" resumes at the same question. Checkpoint after every turn.
6. Fill the Mock Portal, read back name, age, bank_last4, submit only on "haan, bhej do". OTP: simulated SMS plus one "Allow" sheet; Sahayak says "neeche hare button ko dabaiye". Declined: a relative reads it. CAPTCHA: speak each character, user taps it on a large keypad.
7. "Pension kab aayegi?": mock timeline; stuck over 30 days drafts a Hindi grievance with the application ID.

FAILURES (all spoken)
- Confidence below 0.6 or silence: "Maaf kijiye, phir se boliye." After 2 misses switch to yes/no questions.
- "Pata nahi": mark unknown, name the document that settles it.
- Offline: queue the turn, replay on reconnect.
- Unreadable document: ask for a retake.
- Portal error: generate a filled PDF for a service-centre visit.
- Not eligible: say why and name the closest scheme.

ACCEPTANCE
- Seeded widow, 64, reaches an application ID by voice only.
- Seeded married woman, 45, hears why she is not eligible.
- Seeded farmer is eligible only for PM-KISAN.
- Name mismatch blocks submission.
- "ruko" then "wapas" resumes the same question.
- Unit tests cover every rule boundary.
- No full Aadhaar number in storage or logs.
