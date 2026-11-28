Build a clickable hackathon demo of Sahayak, a voice-only assistant helping non-literate rural Uttar Pradesh adults apply for welfare schemes. Users never type or read: they hold one button, speak Hindi, Awadhi or Bhojpuri, and hear every reply.

STACK
- Next.js + TypeScript + Tailwind in a phone frame.
- Speech: browser Web Speech (hi-IN); Sarvam if SARVAM_API_KEY is set.
- LLM (JSON mode) only extracts fields and phrases replies.

UI
- Screens: Talk, Profile, Schemes, Demo Portal (banner: "Demo portal, not the official SSPY site").
- Mic button 120px+, text 22px+, Devanagari font.
- States: listening (pulsing mic), thinking, speaking, error.

DATA
- Profile {age, gender, marital_status, area: rural|urban, annual_income, land_acres, other_pension, docs: {type, name, last4}[]}; each field has source and confirmed flags.
- Rule {scheme, field, op, value, reason_hi, source_url}.
- Session: intake, questions, readback, eligibility, documents, portal, submitted, paused.
- Personas: widow (64, rural, income 40000, Aadhaar "Kamla", ration "Kamala"); married woman (45, income 60000, no land); farmer (52, male, 1.5 acres).

RULES (myscheme.gov.in)
- widow_pension: widow, age >= 18, income <= 200000, no other pension.
- old_age_pension: age >= 60, income <= 46080 rural or 56460 urban, no other pension.
- pm_kisan: cultivable land in own name; exclude income-tax payers.
- Pensions are exclusive; the user picks one.

FLOW (must work)
1. "Pati guzar gaye, koi pension nahi milti" sets marital_status=widow, then one question per missing field and a readback: "Aap 64 saal ki hain, vidhwa hain, zameen nahi hai. Sahi hai?" "Haan" confirms; anything else corrects that field.
2. evaluate(profile, rules) returns eligible, not_eligible or missing_proof with reason_hi.
3. Names come from document fixtures only. Similarity below 0.85 says "Aadhaar mein 'Kamla', ration card mein 'Kamala'. Pehle yeh theek karwana hoga." and blocks submission.
4. "ruko" pauses, "pehle ration card" switches, "wapas" resumes the same question.
5. Fill the Demo Portal field by field, read back name, age, bank_last4, submit only on "haan, bhej do". OTP: simulated SMS plus one "Allow" sheet ("neeche hare button ko dabaiye"). CAPTCHA: speak each character; user taps a large keypad.
6. "Pension kab aayegi?": mock timeline with application ID.

FAILURES (exact spoken line)
- Low confidence or silence: "Maaf kijiye, phir se boliye." After 2 misses, yes/no questions.
- "Pata nahi": "Koi baat nahi, yeh [document] se pata chalega."
- Network loss: "Internet nahi hai. Wapas aate hi yahin se shuru karenge." Queue the turn.
- Interrupted submission: "Form abhi nahi gaya. Bhejne se pehle phir se sunayenge." Resume at readback.
- Portal error: "Website nahi chal rahi. Bhara hua form kendra le jaiye." Generate a PDF.

NEVER: call real government sites or store a full Aadhaar number.

ACCEPTANCE
- Seeded widow reaches an application ID by voice only.
- Married woman hears why she is not eligible.
- Farmer is eligible only for PM-KISAN.
- Name mismatch blocks submission; "ruko" then "wapas" resumes the same question.
