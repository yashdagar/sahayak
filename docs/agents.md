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
- `dialog/understanding.py`
  - `Understander.understand(text, view) -> Extraction`: turns what the user said into facts, a yes or no, a command, or "unknown". `view` says which question is being answered. The app's default `NoModelUnderstander` answers "LLM key not set".
  - Install a real one with `create_app(settings, understander=...)`.

## Testing

- Use fakes at the model boundary, as `tests/scripted.py` (`ScriptedUnderstander`) and `tests/test_agents.py` (`ScriptedGenerator`) do. Never call a real model in CI.
- Test states through `StateMachine.run` and the events they emit, not their internals.
