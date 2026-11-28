# Agents: how to build on the skeleton

The backend has base classes only. No concrete states, intents or prompts are defined yet; they are added per use case on top of these.

Where facts are stored, and how a session decides which person it is for: [data-model.md](data-model.md).

## Rules that do not change

- Eligibility is decided only by `sahayak.eligibility.engine`. An agent may explain a result, never produce one.
- No silent fallbacks. If the language model or the backend is unavailable, the turn fails with a clear error (`503`, `code: understanding_unavailable`) and the app stops until it is back.
- Every greeting or welcome ends with a question, in Hindi and English. `OpeningEndsWithQuestion` enforces it; a draft that keeps failing is rejected, never sent.
- Aadhaar numbers and OTPs are never stored or sent to a model.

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
- `agents/normalise.py`: `normalise(text, expects_otp, stt_confidence)` trims, turns any script's digits to ASCII, collapses spaces, masks any 12-digit run (spaces or hyphens allowed) and, when the state expects an OTP, any 4 to 6 digit run. Empty text or confidence below 0.6 asks again.
- `agents/tools.py`: the 11 tools of the design as Pydantic models, `tool_schema(allowed)` for the model and `parse_tool_call(raw, allowed)`, which rejects bad JSON, bad arguments, a tool not allowed here, or any 12-digit number.
- `agents/pipeline.py`
  - `ToolState`: a user-facing state with `allowed_tools`, `card`, `expects` and `expects_otp`. Implement `apply(call, ctx) -> Transition`; it refuses a call outside `allowed_tools`.
  - `TurnPipeline(machine, model)`: normalise, ask the model for one tool call, validate it, then run the `StateMachine` so the state applies it. An invalid or disallowed call is retried once with the error (`tool.rejected`), then the user hears "samajh nahi aaya". A `TokenBudget` caps model tokens per session.
- `dialog/understanding.py`
  - `Understander.understand(text, view) -> Extraction`: turns what the user said into facts, a name, a yes or no, a command, or "unknown". `view` says which question is being answered.
  - `create_app` picks `ModelUnderstander` (`dialog/model_understanding.py`) over the Groq then Gemini chain when either key is set, else `NoModelUnderstander`, which answers "LLM key not set". Pass `understander=...` to override it in tests.
- `dialog/model_understanding.py`: `ModelUnderstander` sends the rules, the current question and the confirmed facts, with any Aadhaar number masked, and asks for JSON matching `SCHEMA`. Values that fail the `Profile` rules, unknown fields and names with digits are dropped; text that is not JSON means nothing was understood.
- The dialog asks the name first and reads it back in Devanagari and Latin letters before keeping it. A first "no" asks again slowly; from the second "no" it asks the person to spell it letter by letter or type it. A yes or no never also cancels or pauses, and repeating an already confirmed fact is ignored.

## Testing

- Use fakes at the model boundary, as `tests/scripted.py` (`ScriptedUnderstander`) and `tests/test_agents.py` (`ScriptedGenerator`) do. Never call a real model in CI.
- Test states through `StateMachine.run` and the events they emit, not their internals.
