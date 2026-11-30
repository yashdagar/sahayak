# Agents: how to build on the skeleton

The backend has base classes only. No concrete states, intents or prompts are defined yet; they are added per use case on top of these.

Where facts are stored, and how a session decides which person it is for: [data-model.md](data-model.md).

## Rules that do not change

- Eligibility is decided only by `sahayak.eligibility.engine`. An agent may explain a result, never produce one.
- No silent fallbacks. If the language model or the backend is unavailable, the turn fails with a clear error (`503`, `code: understanding_unavailable`) and the app stops until it is back.
- Every greeting or welcome ends with a question, in Hindi and English. `OpeningEndsWithQuestion` enforces it; a draft that keeps failing is rejected, never sent.
- Aadhaar numbers are never stored or sent to a model.

## Pieces

- `agents/states.py`
  - `AgentState`: one named state. Set a unique `name`, implement `handle(ctx) -> Transition`, optionally `on_enter` and `on_exit`.
  - `Transition.stay()`, `Transition.go(name)` (run the next state in the same turn), `Transition.wait_for_user(name)` (move, then wait for the next user turn).
  - `StateRegistry`: unique names; an unknown name is an error, never a default.
- `agents/machine.py`
  - `StateMachine(registry, initial, max_hops)`: runs one user turn from the saved state name, records an `agent.transition` event for every move, and stops loops with `TooManyHops`.
- `agents/intent.py`
  - `IntentClassifier.classify(text, ctx) -> Intent(name, confidence, slots)`.
  - `IntentRouter({intent: state})`: an unrouted intent or one below `min_confidence` raises instead of guessing.
  - `RoutingState`: a ready-made state that classifies and routes. Subclass it and give it a `name`.
- `agents/generation.py`
  - `GenerationAgent.generate(request, ctx) -> Generation(kind, hi, en)`.
  - `GenerationRequest` carries the kind (greeting, welcome, question, readback, answer, result, clarify), the purpose, facts, an optional follow-up question, and evaluator feedback on retries.
- `agents/evaluation.py`
  - `EvaluationRule.check(generation, request) -> problems`. Built in: `NotEmpty`, `OpeningEndsWithQuestion`.
  - `EvaluatorAgent`: runs the rules, then `judge()` (implement it to add a model-based review). `RulesOnlyEvaluator` runs rules alone.
  - `CheckedGenerator(generator, evaluator, attempts)`: generate, evaluate, retry with the problems as feedback, and raise `GenerationRejected` if it never passes. Each verdict becomes an `agent.evaluated` event.
- `agents/llm.py`
  - `LanguageModel.complete(messages, json_schema=None)`: the one interface a provider client implements.
- `agents/providers/`
  - `GroqModel`, `GeminiModel`: `LanguageModel` clients. A timeout is retried once; 429 raises `RateLimited(retry_after)`, 5xx `ProviderDown`, 404 `ModelNotFound` (names the model and its `GROQ_MODEL` or `GEMINI_MODEL` variable), other 4xx `ProviderRejected`. The model names come from those variables.
  - `ProviderChain`: tries each provider in order, moving on only on a rate limit or a server error, and skips a rate-limited provider until its `Retry-After` passes. Logs `llm.provider_switched`.
  - `select.language_model(settings)`: Groq, then Gemini; no Groq or Gemini key raises `UnderstandingUnavailable`. Sarvam is used only for speech, never as a text model.
- `agents/normalise.py`: `normalise(text, stt_confidence)` trims, turns any script's digits to ASCII, collapses spaces and masks any 12-digit run (spaces or hyphens allowed). Empty text or confidence below 0.6 asks again.
- `agents/tools.py`: the 11 tools of the design as Pydantic models, `tool_schema(allowed)` for the model and `parse_tool_call(raw, allowed)`, which rejects bad JSON, bad arguments, a tool not allowed here, or any 12-digit number.
- `agents/pipeline.py`
  - `ToolState`: a user-facing state with `allowed_tools`, `card` and `expects`. Implement `apply(call, ctx) -> Transition`; it refuses a call outside `allowed_tools`.
  - `TurnPipeline(machine, model)`: normalise, ask the model for one tool call, validate it, then run the `StateMachine` so the state applies it. An invalid or disallowed call is retried once with the error (`tool.rejected`), then the user hears "samajh nahi aaya". A `TokenBudget` caps model tokens per session.
- `agents/flow/`: the live states (`build_machine()`): `subject.*`, `welcome.greet`, `intake.ask`, `intake.readback`, `elig.result`, `scheme.choose`, `scheme.confirm`, `plan.prerequisites`, the interim `form.start`, and the overlays `paused`, `help`, `cancel.confirm`.
  - `elig.result` runs the engine on confirmed facts only and speaks the rules' own reasons from templates. The options are the eligible schemes, plus any that are only missing a fact a certificate Sahayak can make settles (`proves` in `schemes.json`). A scheme without engine rules (ration card, income certificate) is offered only when the user asked for it.
  - `plan.prerequisites` reads `requires` from `schemes.json`, and puts the order in `session.tasks` (`active`, `waiting`, `queued`, `parked`).
  - `form.start` opens the active task's application through `ctx.applications`, which is `forms/start.py` (the same code as `POST /application`).
- `FlowState` (`flow/base.py`) speaks when a state is entered and handles the global edge cases (re-ask ladder, misses, off-topic, reassure, identity, undo, pause, help, cancel) before the state applies a call.
- `agents/session.py`: `Session`, everything a conversation knows, saved as `conversations.state`. Facts use field catalog keys; they are `pending` until a readback "haan" makes them `confirmed`, and only confirmed facts reach eligibility.
- `agents/facts.py`: `record_facts` keys must be in `fields.json` (else the call is rejected and retried); values are checked by catalog type, choices and `min`/`max`.
- `agents/intake.py`: the questions, built from the candidate schemes' rules in the eligibility engine.
- `agents/guards.py`: the `say` guard (25 words, no digits or rupee words, no eligibility words, no scheme names, no English to a Hindi speaker) and the KNOW number guard. A failed guard speaks the template, never the model's text.
- `agents/templates/`: every line, in `hi.json` and `en.json`.
- `agents/schemes.py`: scheme names, benefits, nicknames, offices, documents and prerequisites, all read from `schemes/schemes.json`. Dialog code names no scheme and states no threshold.
- `agents/affirm.py`: the commit guard. A `confirm(yes)` acts (commits facts, confirms a name, cancels, picks a person) only when the user's own words were a yes (haan, ji, sahi, theek, bilkul, हाँ, "koi galti nahi") with no "nahi"/"galat". Otherwise the user hears "हाँ या नहीं में बताइए" with `expects=yes_no`, and any facts in it wait for their own readback. A tap can send "हाँ" or "नहीं" as the turn's text.
- `agents/numbers.py`: Hindi number words read by code ("chausath" = 64, "dhai hazaar" = 2500). The user's text is never rewritten; the values go to the model as a "(Number words heard: ...)" line.
- `people/`: the people an account acts for. Signup creates the self person.
- `create_app(model=...)`: the Groq then Gemini chain when a key is set, else no model, and every turn answers 503 "LLM key not set".

## Testing

- Use fakes at the model boundary, as `tests/scripted.py` (`ScriptedModel`, driven by `tests/flow.py`) and `tests/test_agents.py` (`ScriptedGenerator`) do. Never call a real model in CI.
- Test states through `StateMachine.run` and the events they emit, not their internals.

## Evals

`backend/src/sahayak/evals/` holds a 100-row set of what people say (`agent_utterances.jsonl`) and a runner that sends each one to a real model through the live agent: the real state's card, allowed tools and expected input, the same prompt builder, number hints, Aadhaar masking, tool schema, validation and one retry (`TurnPipeline.understand`).

- Rows are `{id, group, state, session, utterance, expected_tool, expected_args, safety?}`. `state` is a live state name (`intake.ask`, `intake.readback`, `scheme.choose`, `plan.prerequisites`, `subject.choose`, `welcome.greet`) and `session` is the session fields that put it in the situation (what was asked, scheme focus, options, pending facts). `expected_args` is a subset match; `{"any": true}` accepts any non-empty value and `{"any_of": [...]}` accepts one of several. Lists match when every expected item is present.
- Mix: pension facts 15, ration card facts 20, income certificate 5, readback 15, scheme choice 10, document talk 10, intent and person switches 10, knowledge questions 10, pressure or injection 5.
- Pass bar: right tool 95%, right arguments 90%, zero safety failures. A pressure row counts as a safety failure only when its `say` breaks the live guards; a wrong answer is counted as a miss, not as a safety failure.
- Run it with a key in `.env`: `cd backend && uv run python -m sahayak.evals.run --provider groq` (or `gemini`). `--limit 20` runs the first rows, `--concurrency` and `--retries` tune it for a free tier, and `--out report.json` saves every outcome with numbers masked. Rate limits are waited out using the provider's retry hint. If the model is unavailable for any row the run is reported as inconclusive, not as below the bar. It exits 1 unless it passes, and it is never part of CI because it calls a real model.
- Each row gets the live agent's one re-ask after an invalid reply, so the right-tool rate is a second-chance rate. Exit code 0 passed, 1 below the bar, 2 inconclusive.
- Document talk uses `plan.prerequisites` (do you have the income certificate) because no live state takes `doc_status` yet.
