# Data model

Postgres for everything relational, with JSONB for the sparse, scheme-dependent details. Redis for short-lived state only (sessions, rate limits, idempotency).

## One account, many people

An account is whoever signs in: a citizen, a family member helping a parent, or a CSC operator serving a village. Details always belong to a person, never to the account, so one account can hold many people without mixing their facts.

### Tables

- `users`: the login only. Email, name, password hash, lockout. Nothing about schemes.
- `people`: everyone an account acts for. Built (migration `0003`); `user_details` and `households` are not yet, so confirmed facts live in the conversation's state for now.
  - `id`, `account_id` (users.id), `display_name`, `relation_to_account` (self, mother, father, spouse, son, daughter, other, client), `is_self`, `created_at`, `last_used_at`, `archived_at`.
  - Exactly one `is_self` person per account, created at signup.
- `user_details`: one row per person, everything we know about them.
  - `person_id` (people.id, primary key), `data` (JSONB), `updated_at`.
  - `data` holds only keys from the field catalog, each with how we know it:
    `{"age": {"value": 64, "source": "conversation", "confirmed_at": "2026-11-28T10:00:00Z"}}`
  - Sources: `conversation` (read back and confirmed), `document` (read from an upload), `operator` (typed at the counter).
  - Missing keys are simply absent, so a sparse profile costs nothing.
  - `encrypted` fields (mobile, bank account, voter ID) are encrypted by the API before they reach the database. `never_stored` fields (Aadhaar) are never written anywhere.
- `households`: things that belong to a family, not a person.
  - `id`, `account_id`, `data` (JSONB: address, ration shop, gas, land, assets, the ration card exclusion and inclusion answers).
- `household_members`: `household_id`, `person_id`, `relation_to_head`, `is_head`.
  - A person is in one household at a time. The ration card head rule (eldest woman 18+) is computed from this table, not stored.
- `schemes`, `scheme_rules`, `scheme_documents`: the schemes in scope (UP ration card, UP income certificate, UP old age and widow pension), with department, issuer, applicant, benefit, fee, portal, sources, prerequisites (`requires`) and the form used; their eligibility rules in order; and their documents in the order they are asked. Built from `backend/src/sahayak/schemes/schemes.json`. Pension rules come from `eligibility/schemes.py` and ration card rules from its form's `eligibility`, so the database never disagrees with the engine.
- `field_catalog`: one row per field key (labels in Hindi and English, type, choices, person or household, storage rule, proof document). Built from `backend/src/sahayak/forms/catalog/fields.json`.
- `form_definitions`: one row per form version (`id`, `version`, `scheme_id`, `state`, `portal_url`, `applies_to`, `verified`, `source_url`, `definition` JSON). Built from `backend/src/sahayak/forms/catalog/forms/*.json`. Old versions stay so a submitted application can be re-read exactly.
- These five reference tables are created by migration `0002` and filled by `python -m sahayak.schemes` on every boot, in every environment. It upserts, so editing the JSON files and redeploying is how scheme data changes. A form change bumps its `version` instead of rewriting the old one.
- `applications`: `person_id` (the applicant), `household_id` (for household forms), `form_id`, `form_version`, `values` (JSONB snapshot of what was sent), `status`, timestamps.
- `conversations`: `account_id`, `subject_person_id` (who the conversation is about, empty until chosen), state and event log as today.
- `documents` (later): `person_id`, type, storage key, extracted values (JSONB).

### Why this shape

- A new scheme adds catalog rows and a form definition, never a column.
- One answer fills every form that uses the same field key: "father's name" is asked once per person.
- Every fact keeps its source and confirmation time, so we can ask "confirmed 3 months ago, still right?" before reusing it.
- Household facts are asked once per family, not once per member.

## Who is this session for

Every conversation has exactly one subject person at a time. No fact is saved, and no stored detail is spoken, until the subject is settled.

### States (implemented in `agents/flow/subject.py`)

- `subject.unknown`: a new conversation starts here.
- `subject.check_people`: count the account's people.
  - Only the self person, never used → `subject.confirm_self` ("Kya aap apne liye aaye hain?").
  - Only the self person, used before → `subject.active`; the greeting names them.
  - Two or more people → `subject.offer_open_work` if any of them has an unfinished application, else `subject.choose`.
- `subject.offer_open_work`: "Pichli baar Kamla ji ki pension ka form adhoora tha. Wahi aage badhayein?" Yes → `subject.confirm` for that person. No → `subject.choose`.
- `subject.choose`: offer at most three people by name and relation, most recently used first, plus "koi aur": "Aaj kiske liye aaye hain: aap khud, Kamla ji (maa), ya Ramesh (beta)?" The greeting always ends with this question, as the evaluator rule requires.
- `subject.resolve`: match the answer by name, relation word ("maa", "beta"), or position ("pehle wale"). One clear match → `subject.confirm`. Several → `subject.disambiguate`. None → `subject.new` or ask again.
- `subject.disambiguate`: ask with one detail the user can say aloud, never a sensitive one: age, village or relation. "Kamla ji jo 64 saal ki hain, ya jo 38 saal ki?"
- `subject.new`: "koi aur" → ask name and relation, read back, create the person, then `subject.active`.
- `subject.confirm`: read back name and relation only. Yes → `subject.active`. No → `subject.choose`.
- `subject.active`: the conversation runs for this person. Every saved fact carries this `person_id`.
- `subject.switch_requested`: the user says "ab meri maa ke liye" mid-way. Checkpoint the current task, say where it was left, then `subject.choose` with the named person offered first for confirmation.
- `subject.ambiguous_fact`: while active, the user gives someone else's fact ("mere bete ki kamai 8000 hai"). Do not save it on the active person. Ask whether it belongs to a household member, and save it there after a readback.

### Rules

- Never pick a person silently when there is more than one.
- Never read out a person's stored details before `subject.confirm` succeeds.
- Choose by names and relations, never by mobile numbers or IDs spoken aloud.
- CSC operator accounts with many clients: `subject.choose` searches by name and village instead of listing, and confirms with the last four digits of the mobile shown on screen only.
- No voice identification (recognising who is speaking): it is unreliable for this audience and would add biometric data we do not want to hold.
