Build a working prototype of Sahayak, a voice-first assistant that helps rural Indians who cannot read apply for welfare pensions. The user is Kamla Devi, 64, an Awadhi/Hindi-speaking widow in rural Uttar Pradesh. She never types or reads; she holds one button, speaks, and hears every answer spoken back.

STACK
- Mobile-first web app (Next.js + TypeScript + Tailwind), rendered in a phone-sized frame, Hindi UI labels in large text.
- Speech-to-text: Sarvam Saaras API (hi-IN); fall back to the browser Web Speech API if no key. Text-to-speech: Sarvam Bulbul (hi-IN); fall back to speechSynthesis.
- LLM (any JSON-mode model) only for understanding speech into structured fields and phrasing replies. It must never decide eligibility.
- All state in the browser (IndexedDB). No backend database. No Aadhaar number is ever stored, only the last 4 digits.

SCREENS
1. Home: one large circular hold-to-talk button, a waveform while recording, the last spoken reply as large text, and a "Ruko" (pause) button.
2. Profile: cards for confirmed fields (name, age, gender, marital status, husband's death year, annual family income, land, district, bank last 4 digits), each with source: "voice", "Aadhaar QR" or "passbook".
3. Schemes: one card per scheme with status Eligible / Not eligible / Missing proof and the plain-Hindi reason from the rules engine.
4. Documents: camera capture for Aadhaar QR and passbook, with detected fields and any mismatch shown in red.
5. Mock Portal: an embedded imitation of the UP SSPY widow pension form (name, father/husband name, DOB, address, income, bank account, IFSC, a 5-character text CAPTCHA, an OTP field, a Submit button). Sahayak fills it visibly, field by field.
6. Status: application ID, status timeline, and a "Shikayat" (grievance) draft.

CORE FLOW (each step is speech in, speech out)
1. User says "Mere pati do saal pehle guzar gaye, koi pension nahi milti." The LLM extracts intent=find_schemes and marital_status=widow.
2. The agent asks one short question at a time for each missing field. After 3-4 answers it reads back a summary ("Aap 64 saal ki hain, vidhwa hain, zameen nahi hai. Sahi hai?"). "Haan" confirms; any other reply is treated as a correction to the named field.
3. Rules engine: a pure TypeScript function evaluate(profile, rules) over JSON rule files for 3 schemes: UP widow pension, UP old-age pension, PM-KISAN. Each rule has field, operator, value, a Hindi explanation and a source_url. Use placeholder thresholds in a single config file marked "verify against official guideline". Output per scheme: eligible / not eligible / missing proof, with the rules that decided it.
4. "Pension ke liye apply karo": names and numbers come only from documents, never from speech. Parse the Aadhaar Secure QR (mock the decode with a fixture JSON if no library) and OCR the passbook (mock with a fixture). Compare names with fuzzy matching (normalised Levenshtein, threshold 0.85); below the threshold, warn aloud: "Aadhaar mein 'Kamla', ration card mein 'Kamala'. Pehle yeh theek karwana hoga." and block submission.
5. Interruptions at any point: "ruko" pauses, "pehle ration card" switches task, "wapas" resumes. The flow state is saved after every turn and nothing is lost.
6. Submission: fill the Mock Portal from the confirmed profile, read back only name, age and account last 4 digits, and wait for "haan, bhej do". OTP: show a simulated SMS and a single "Allow" consent sheet that autofills the code; if declined, a relative may read the code aloud. CAPTCHA: speak each character and show a large keypad with those characters to tap in order. Then show the generated application ID.
7. "Meri pension kab aayegi?" shows a mock status (Submitted, Verified by BDO, Sanctioned, Payment sent) and, if stuck over 30 days, drafts a grievance in Hindi with the application ID.

FAILURE STATES (all must be handled and spoken)
- ASR confidence below 0.6 or empty audio: "Maaf kijiye, phir se boliye." After 2 failures, offer yes/no questions.
- User does not know a value ("pata nahi"): mark the field unknown and explain which proof would settle it.
- Network loss: queue the turn and replay it when back online.
- Document unreadable: ask for a retake with a spoken tip (more light, hold steady).
- Mock portal error or timeout: produce a filled PDF of the form plus a spoken instruction to take it to a service centre.
- Not eligible: say why, and name the nearest scheme she may qualify for.

ACCEPTANCE CRITERIA
- The full Kamla journey from step 1 to the application ID completes by voice alone, with zero typing.
- The rules engine has unit tests for every rule, including boundary ages and income limits.
- The name mismatch blocks submission until resolved.
- Saying "ruko" mid-question and "wapas" later resumes at the same question.
- No full Aadhaar number exists anywhere in storage or logs.
- Seed data: 3 personas (Kamla eligible, a 45-year-old married woman not eligible, a farmer eligible for PM-KISAN only) selectable from a hidden demo menu.
