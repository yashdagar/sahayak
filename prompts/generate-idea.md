You are writing a hackathon submission. Write the Activity 1 "Idea" text for Round 1 of "India Runs on Voice" (Scaler x Wispr Flow), Civic Services track.

BRIEF (verbatim): "Describe a voice-first product idea for people in India. Say who has the problem, where and how often it hurts, and why speaking is the main way people would use your product." It must cover: (1) the problem, one specific problem people in India face; (2) who has it, where and how often; (3) the voice-first product: what people say to it and what it does, step by step; (4) why voice comes first: why speaking is the main way people would use it, not a feature added on top. An AI check grades it. It "looks most at whether voice is essential to using your product, then at how specific the problem is". Hard limit: 50-500 words.

PRODUCT (Sahayak), fixed decisions:
- Voice agent on any Android phone for non-literate adults in rural Uttar Pradesh (Hindi, Awadhi, Bhojpuri speakers). No human intermediary in the loop; it replaces the paid form-filling agent.
- Launch scope: UP widow pension, UP old-age pension, PM-KISAN.
- Works even if the user does not know which schemes they qualify for: it asks about their situation and tells them what they can claim.
- Agent loop asks short questions one at a time, reads back a summary for confirmation, re-asks on low-confidence speech. Confirmed fields are saved on the phone as one profile reused across schemes.
- A deterministic rules engine (not the LLM) decides eligibility from official, source-linked criteria and explains why or what proof is missing.
- Names and numbers come from documents, never speech: on-device decoding of Aadhaar's signed QR (number masked), passbook reading, optional DigiLocker. Cross-document name mismatch (e.g. "Kamla" vs "Kamala") is flagged aloud before applying.
- User can say "ruko" to pause or switch to another scheme mid-flow; state is saved every turn.
- Submission: the official SSPY portal opens inside the app and is filled from the profile; only key fields are read back (name, age, account's last 4 digits); submits only after spoken consent ("haan, bhej do"). OTP via Android SMS User Consent (one "Allow" tap) or a relative reads it. CAPTCHA characters spoken one by one with a large matching keypad, or a relative helps. If the portal fails: a checked form for one service-centre visit.
- Later: spoken status check; a stalled case gets a drafted grievance with the application ID.

VERIFIED FACTS you may use (use no other numbers):
- J-PAL randomised study of Delhi's widow pension: under 1% of eligible women completed the application unaided; information alone helped only literate women; form-filling assistance raised completed applications by 41% (6.2 percentage points) over control.
- The central government runs 800+ welfare schemes (CEGA, UC Berkeley).

STYLE RULES
- Do NOT use a named persona or a story about one person. State the user groups and cases concisely and technically (e.g. widow, 60+, smallholder farmer; name mismatch across documents).
- Keep a few short sample utterances in Hindi/Awadhi (romanised) so the step-by-step voice flow is concrete.
- Use the four headings: "The problem:", "Who has it, where and how often:", "The voice-first product:", "Why voice comes first:". Numbered steps under the product.
- 420-480 words. Plain, precise English. No em dashes, no marketing adjectives, no claims beyond the facts above.

For reference, the current draft (it uses a persona, which we want to remove; improve on it):
<<<
{v3}
>>>

Output only the submission text, nothing else.
