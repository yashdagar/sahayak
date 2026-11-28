Who benefits: Adults in rural Uttar Pradesh who qualify for a welfare pension but cannot read the form: first widows and elderly people like Kamla Devi, then small farmers for PM-KISAN. Their families benefit too, because a son or daughter no longer loses a day's wage taking them to a form-filling centre. Honest local agents benefit when people come to them with an already-checked form instead of an error-filled one.

What changes for them:
- Before: Kamla does not know she qualifies, pays an agent to fill a form she cannot read, and makes repeated trips. A spelling mismatch between Aadhaar and ration card surfaces only as a rejection months later.
- After: She speaks for ten minutes in her own dialect, hears which schemes she qualifies for and why, fixes the mismatch before applying, approves the key fields by voice and submits from her own phone. Later she asks "meri pension kab aayegi?" instead of travelling to ask.

How we'd know (pilot: 2 villages in Sitapur, matched against 2 comparison villages, 3 months):
1. Completed applications per eligible person who starts. Baseline: under 1% of eligible widows completed the form alone in J-PAL's Delhi study. Collected from on-device session logs, shared only with consent.
2. Rejection rate for document errors. Baseline: the comparison villages' rejection reasons from the SSPY portal status. Collected from status checks in the app.
3. Trips and money spent per approved application. Baseline and follow-up from a short spoken survey in both groups.
4. Time from first conversation to first payment, from status checks and the user's confirmation that money arrived in the account (application status is not payment status, so we track both).
5. Voice quality: readback corrections per session by dialect, and sessions abandoned mid-flow. A rising correction rate in a dialect tells us where speech recognition is failing.
Success looks like a large rise in completed applications, fewer rejections for mismatches and fewer paid trips, with no rise in wrongful submissions.

Risks and who might be left out:
- People without an Android phone, or whose Aadhaar-linked SIM is with someone else: they need a relative's help or a shared village phone.
- Speakers of dialects the speech model handles poorly: readback catches errors, but repeated failure may push them away. We track abandonment by dialect.
- A wrong eligibility rule could send someone on a wasted trip. Rules are written from official guidelines with a source link and reviewed when schemes change.
- Shared phones risk exposing a profile. Data stays on the device, the Aadhaar number is masked, and the profile can be deleted by voice.
- Agents who earn from form-filling may lose income; some may resist or spread distrust.
- Portal changes can break autofill; the fallback is a checked form taken to a service centre once.
