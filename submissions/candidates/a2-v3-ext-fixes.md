You are building a clickable prototype for a hackathon demo: Sahayak, a voice-only assistant helping non-literate adults in rural Uttar Pradesh find and apply for welfare pensions. The user never types or reads. They hold one button, speak Hindi, Awadhi or Bhojpuri, and hear every reply.

STACK
- Next.js + TypeScript + Tailwind, one page in a phone frame.
- Speech default: Web Speech API (hi-IN) and speechSynthesis. If SARVAM_API_KEY is set, use Sarvam Saaras (STT) and Bulbul (TTS).
- LLM (JSON mode) only extracts fields and phrases replies, never decides eligibility.

UI
- Screens: Talk, Profile, Schemes (with status timeline), Demo Portal.
- Mic button at least 120px, text at least 22px, Noto Sans Devanagari, high contrast.
- States: idle, listening (pulsing mic), thinking (spinner), speaking (waveform), error (red, also spoken).
- Demo Portal banner: "Demo portal, not the official SSPY site". Fields: name, husband name, DOB, income, account, IFSC, CAPTCHA, OTP.

SEED DATA (thresholds: verify against official guideline)
- Personas: widow {age 64, F, widow, income 40000, land 0, aadhaar_name "Kamla", ration_name "Kamala"}; married {age 45, F, married, income 60000, land 0}; farmer {age 52, M, married, income 90000, land 1.5}.
- Rules {field, operator, value, reason_hi, source_url}: widow_pension: widow, age >= 18, income <= 200000. old_age_pension: age >= 60, income <= 46080. pm_kisan: land > 0.

MUST WORK FOR DEMO
1. User: "Pati guzar gaye, koi pension nahi milti." Extract marital_status=widow.
2. One question per missing field, then read back: "Aap 64 saal ki hain, vidhwa hain, zameen nahi hai. Sahi hai?" "Haan" confirms; anything else corrects that field.
3. evaluate(profile, rules) returns eligible / not_eligible / missing_proof with reason_hi per scheme.
4. "Pension ke liye apply karo": names come from document fixtures only. Name similarity below 0.85 speaks "Aadhaar mein 'Kamla', ration card mein 'Kamala'. Pehle yeh theek karwana hoga." and blocks submission.
5. "ruko" pauses, "pehle ration card" switches, "wapas" resumes the same question.
6. Fill the Demo Portal field by field, read back name, age, bank_last4, submit only on "haan, bhej do". OTP: simulated SMS plus one "Allow" sheet; Sahayak says "neeche hare button ko dabaiye". CAPTCHA: speak each character, user taps it on a large keypad.
7. "Pension kab aayegi?": mock timeline with application ID.

FAILURES (all spoken)
- Low confidence or silence: "Maaf kijiye, phir se boliye." After 2 misses, switch to yes/no questions.
- "Pata nahi": mark unknown, name the document that settles it.
- Unreadable document: ask for a retake.
- Portal error: generate a filled PDF for a service-centre visit.
- Not eligible: say why and name the closest scheme.

STRETCH
- IndexedDB persistence, offline turn queue, real Aadhaar QR and passbook OCR, grievance draft when stuck over 30 days, unit tests for every rule boundary.

DO NOT
- Call any real government site.
- Store or log a full Aadhaar number (last 4 only).
- Show a keyboard or text input in the main flow.

ACCEPTANCE
- Widow reaches an application ID by voice only, in under 60 seconds.
- Married woman hears why she is not eligible.
- Farmer is eligible only for PM-KISAN.
- Name mismatch blocks submission.
- "ruko" then "wapas" resumes the same question.
