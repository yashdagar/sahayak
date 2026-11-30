# Events and endpoints

The contract between the backend and the app. Everything marked **built** exists on `main` today. Everything marked **planned** is the shape the backend will ship, so the app can be built against it now. Every planned field is optional for the app: ignoring it must never break a screen.

## Conversation envelope

Every call that changes a conversation returns:

```json
{
  "conversation": {
    "id": "uuid",
    "phase": "string",
    "state": "welcome.greet",
    "profile": {"age": 67, "state": "UP"},
    "unknown": ["annual_income"],
    "last_seq": 41
  },
  "events": [{"seq": 40, "type": "agent.speaking", "at": "2026-11-29T10:00:00Z", "payload": {}}]
}
```

- `seq` grows by one per stored event. The app keeps the highest `seq` it has seen and asks for the rest with `GET /api/conversations/{id}/events?after=<seq>`.
- `agent.transition` is internal and never stored or sent on replay.
- No event, log or payload ever contains a full Aadhaar number, a full account number or a full mobile number. Masked values only.

## Conversation endpoints (built)

- `POST /api/conversations` creates a conversation and runs the first turn. Returns the envelope, status 201.
- `GET /api/conversations/current` returns the person's open conversation, or 404.
- `POST /api/conversations/{id}/turns` takes one turn. Body: `{"text": "...", "stt_confidence": 0.9, "action": {"type": "choose", "ordinal": 2}}`. `action` is optional. `action.type` is `choose` (with `ordinal`) or `change` (with `field`). A turn without a model key answers `503 understanding_unavailable`.
- `GET /api/conversations/{id}/events?after=<seq>` replays events.
- Writes need an `Idempotency-Key` header. The same key returns the first answer.

## Events the app listens to

### agent.speaking (built)

What Sahayak says and what it wants back. The app speaks `hi` or `en` by the chosen language and switches its input by `expects`.

```json
{
  "kind": "question",
  "hi": "...",
  "en": "...",
  "expects": "yes_no",
  "state": "intake.ask",
  "field": "annual_income",
  "input": {},
  "options": []
}
```

- `kind` is one of `greeting`, `question`, `readback`, `clarify`, `result`, `paused`, `cancelled`, `finished`, `form`, and (planned) `answer`.
- `expects` is one of:
  - `open`: free speech or typing. The text box is always visible anyway.
  - `yes_no`: show two large buttons, हाँ and नहीं. A tap sends a normal turn with that text.
  - `number`: show a number keypad. When `input.masked` is true, show dots, never the value.
  - `choice`: show `options` as numbered cards. A tap sends `{"type": "choose", "ordinal": n}`.
  - `document`: show the camera and gallery picker (see Documents).
  - `tap`: show only the big tap button named in `input.label_*` (for example "Haan, bhejo").
- `field` is the catalog key being asked, when there is one.
- `input` (built on form questions, [PR #38](https://github.com/yashdagar/sahayak/pull/38)): `{field, label_hi, label_en, type, max_length, masked}`. `type` is `text`, `number`, `date`, `choice` or `yes_no`.
- `options` (built on choice questions): list of `{n, hi, en, value}`.

### agent.reask (built)

`{state, reason}`. The last answer could not be used and the same question is asked again. The app should not clear the screen.

### turn.silent (built)

`{state}`. The mic heard nothing. The reply is a normal `agent.speaking`.

### profile.updated (built)

`{profile, pending, unknown}`. `profile` is the confirmed facts by catalog key. `pending` is facts heard but not yet confirmed. `unknown` is facts the person said they do not know.

### subject.selected (built)

`{person_id, relation}`. Who the application is for.

### plan.updated (built)

`{tasks: [{scheme_id, status, waiting_for}]}`. `status` is `active`, `waiting` or `parked`. The home screen lists the tasks.

### eligibility.result (built)

`{results: [{scheme_id, status, missing, reasons}], closest_scheme_id}`. `status` is `eligible`, `not_eligible` or `missing_proof`.

### scheme.* (built)

- `scheme.chosen`: `{scheme_id}`.
- `scheme.answered`: `{state, topic, scheme_id}`. The reply follows as `agent.speaking` (see Scheme questions).

### form.* (built)

- `form.opened`: the application snapshot (below).
- `form.field_filled`: `{field, label_en, label_hi, value, index, source}`. `value` is masked for masked fields. `source` is `profile`, `answer` or `tap`. The app animates the field filling in.
- `form.field_changed`, `form.field_cleared` (planned): same shape as `form.field_filled`, with `value` null on clear.
- `form.ready_for_consent`: the snapshot, status `review`.
- `form.consented`: `{at, form_hash, speaker}`. `speaker` is `self` or `relative`.
- `form.consent_declined`: the snapshot, back to collecting.
- `form.submitted`: `{reference, simulated, ...snapshot}`. `simulated` is true until a real portal adapter is on.
- `form.cancelled`: `{}`.

### input.masked (built)

`{state, kinds}`. Something the person said was masked before the model saw it. The app shows nothing.

### Internal events

`tool.accepted`, `tool.rejected`, `guard.rejected`, `confirm.*`, `answer.rechecked`, `llm.provider_switched`, `agent.intent`, `agent.evaluated`. For logs and evals only. The app ignores them.

## Application snapshot (built)

```json
{
  "scheme_id": "up_old_age_pension",
  "title_en": "...",
  "title_hi": "...",
  "portal_url": "https://...",
  "status": "collecting",
  "reference": null,
  "fields": [
    {
      "id": "applicant_name",
      "label_en": "...",
      "label_hi": "...",
      "section": "applicant",
      "kind": "text",
      "choices": [],
      "at_portal": false,
      "filled": true,
      "value": "Kamla Devi"
    }
  ],
  "missing": ["bank_account_number"]
}
```

- `status` is `collecting`, `review`, `submitted` or `cancelled`.
- Field ids are catalog keys from `forms/catalog/fields.json`.
- `at_portal` fields are done by the person on the portal and are never filled here.

## Application endpoints

Built:

- `GET /api/applications` lists the person's applications: `{id, conversation_id, scheme_id, title_en, title_hi, status, reference, created_at, updated_at}`.
- `GET /api/applications/{id}` returns `{id, conversation_id, created_at, updated_at, application: snapshot}`. Owner only.
- `POST /api/conversations/{id}/application` opens one. Body `{scheme_id}`.
- `GET /api/conversations/{id}/application` returns the snapshot.
- `PUT /api/conversations/{id}/application/values` sets typed values: `{values: {field: value}}`. Returns `{id, application, events}`. A bad value is `422` with `{field, en, hi}`.
- `POST /api/conversations/{id}/application/consent` takes `{agree: bool}`.
- `POST /api/conversations/{id}/application/cancel`.

- `GET /api/applications/{id}/status`: the timeline. Owner only (404 otherwise). `409` until the application is submitted.

```json
{
  "application_id": "uuid",
  "reference": "SHY-261129-465369",
  "simulated": true,
  "current": "block_verification",
  "document_ready": true,
  "certificate_ready": false,
  "steps": [
    {"key": "submitted", "label_en": "Submitted", "label_hi": "जमा हुआ", "at": "2026-11-29T10:00:00Z", "done": true},
    {"key": "block_verification", "label_en": "Block office is checking", "label_hi": "...", "at": null, "done": false},
    {"key": "approved", "label_en": "Approved", "label_hi": "...", "at": null, "done": false},
    {"key": "first_payment", "label_en": "First payment sent", "label_hi": "...", "at": null, "done": false}
  ]
}
```

  Steps are always the same four keys, in this order; labels change per scheme (an income certificate ends with "Certificate ready"). `at` is null until reached. The mock moves one step every `PORTAL_MOCK_STEP_SECONDS` (45 by default). `simulated` is true until a real portal adapter is on.

- `GET /api/applications/{id}/document`: a PDF with Hindi and English text, always labelled as a demo.
  - `?kind=acknowledgement` (default) is available as soon as the application is submitted (`document_ready`).
  - `?kind=certificate` is available only for an income certificate once `certificate_ready` is true. Otherwise `404 {"code": "not_available"}`.
  - `200` with `Content-Type: application/pdf` and `Content-Disposition: attachment`. Masked values only.

## Complaints (built)

- `POST /api/applications/{id}/grievance` takes `{category, note?}` and returns `{reference, category, simulated, letter_hi, letter_en}`. `category` is `payment_not_received`, `status_stuck`, `wrong_details`, `bribe_demanded` or `other`; `note` is at most 200 characters. The letter is a template; only the note is free text. Owner only, and only for a submitted application.
- `POST /api/applications/{id}/grievance/letter` takes the same body and returns the letter as a PDF, labelled as a demo. It is a POST so the note stays out of URLs and logs.
- The reference is `GRV-` plus the date and six digits from the application reference, category and note, so the same complaint gets the same number. Nothing is stored and nothing is filed with a real portal yet.

## Scheme questions (planned)

After a person is told they are eligible, they can ask about a scheme in any state, including while giving form details. There is no new screen and no new endpoint: the question is a normal turn.

- The turn goes to the `know` overlay. The answer is an `agent.speaking` with `kind: "answer"` and `expects` copied from the question that was pending, so the app's input does not change.
- The answer event carries `{scheme_id, topic, source}` where `source` is `knowledge` or `not_in_kb`.
- When `source` is `not_in_kb`, the spoken text says it does not know and points to the office. It never guesses.
- Right after the answer, the pending question is asked again as a second `agent.speaking` with the same `field` and `expects`. The app treats the pair as one exchange.

## Documents (built)

- `agent.speaking` with `expects: "document"` (planned on the server, built in the app) carries `input: {doc, label_hi, label_en, outline: "card|page"}`. The app shows a frame with the label, a "Use a sample" button that posts `{doc, demo: true}`, and "I do not have it", which is sent as the answer. It has no camera or scanner yet.
- `POST /api/conversations/{id}/documents` takes JSON `{doc, qr?, text?, demo?}`. `doc` is `aadhaar`, `bank_passbook`, `income_certificate`, `ration_card`, `death_certificate` or `unknown`.
  - `qr`: the text of an Aadhaar secure QR. It is decoded on the server; only the name, year of birth, gender, address and the last four digits are kept, and no full number is ever returned.
  - `text`: the text read from the document on the device.
  - `demo: true`: uses the labelled demo document for that `doc`. With none of the three the call is `422`.
  - Returns `{conversation, events}`.
- Events: `docs.received` `{doc, source}` (`source` is `qr`, `ocr`, `demo` or `typed`), `docs.checked` `{doc, ok, matched: [field], mismatched: [field], source}`, and one `docs.mismatch` `{doc, field}` per mismatched field. `field` is `name`, `age` or `annual_income`.
- A name matches when it is the same name in Hindi or English, with honorifics ignored, at a similarity of 0.85 or when one name contains the other.

## Submission

- Built: when the portal cannot be reached, the spoken or tapped yes does not send the form. The application stays in `review`, and a `form.fallback` event `{reason_en, reason_hi, printable_url}` is sent before the question "shall I try again?" (`expects: "yes_no"`).
- Built in the app: on `form.fallback` the chat shows a card with a "Download the printed form" button that fetches the printable PDF, until the form is submitted or cancelled.
- Built: `GET /api/conversations/{id}/application/printable` returns a PDF of the filled form, what is still missing, and the papers to bring with where to get each. Owner only.
- Built: the reference of a submitted application comes from the form hash, so sending the same form again is the same filing.
- Planned on the server, built in the app: `submit.captcha`: `agent.speaking` with `expects: "tap"` and `input: {captcha: true, image_url}`. The app shows the picture above the text box and sends what the person types as a normal turn. `image_url` may be absolute or a path on the API host. Sahayak never solves it.

## Speech (built)

- `POST /api/speech/transcribe?language=hi-IN|en-IN&mode=transcribe`: the raw audio is the request body. Returns `{transcript, language}`. An empty `transcript` means nothing was heard.
- `POST /api/speech/speak`: `{text, language}` returns `audio/wav`. Lines with four or more digits in a row are never cached. Signed-out callers are limited to 300 characters.
- With no Sarvam key, or when Sarvam is unreachable, both answer `503` and the app keeps the conversation and falls back to typing for that turn.

## Errors

- `401`: sign in again.
- `404`: not found or not yours.
- `409`: the conversation changed under the call, or the application cannot do that now. Try again.
- `422`: `{field, en, hi}` for a form value, or the usual validation list.
- `503 understanding_unavailable`: no text model reachable. The app speaks and shows a plain apology and keeps the text box.

## Papers before the form (built, `COLLECT_DOCUMENTS=true`)

- After the person picks a scheme, `docs.request` asks for each paper the form needs, one at a time. `agent.speaking` has `expects: "document"` and `input: {doc, kind, label_hi, label_en, outline, sample: true}`. `doc` is the paper's key (`aadhaar_copy`, `bank_passbook_first_page`, `income_certificate`, `applicant_photo`, `husband_death_certificate`, ...), `outline` is `card`, `page` or `face`.
- The app opens the camera or a file picker, then `POST /api/conversations/{id}/documents/upload` as multipart with `doc` and `file` (a PNG, JPEG or PDF, at most 8 MB). The "Use a sample" button sends `POST /api/conversations/{id}/documents` with JSON `{doc, demo: true}`.
- The answer is the usual `{conversation, events}`: `docs.received {doc, kind, source}`, `docs.checked {doc, ok, matched, mismatched, source}`, then either the next paper's `agent.speaking`, or `docs.mismatch {doc, field}` and a yes or no question ("is what you told me right?"), or the form opening.
- "Not now" is spoken or typed, and the paper is left for later. The IFSC read from the passbook fills the form field.
- Until a real OCR provider is set, any file is read by a demo reader as the person's own paper. A file name containing `wrong`, `mismatch` or `galat` is read with a different name and income, so the mismatch path can be shown.
- `submit.captcha`: before the form is sent, `agent.speaking` has `input: {captcha: true, image_url, length, label_hi, label_en}`. The person types the letters as a normal turn; a wrong answer brings a new picture.
