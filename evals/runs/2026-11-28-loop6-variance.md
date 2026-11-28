# Loop 6: external-eval fixes and run-to-run variance

Each candidate graded with prompts/evaluator.md in fresh chats: ChatGPT temporary chats x3, Gemini new chats x2.

## Activity 1
- a1-v6-ext-fixes (463 words): ChatGPT 95, 95, 95 (C5 credibility 3 each); Gemini 100, 100.
- a1-v4-claude (485 words, previous): ChatGPT 95, 96, 95 (C5 3 each). The earlier single 97.5 was noise.
- C5 reasons: OTP mechanism, portal automation (API vs WebView, fallback if blocked), document reading mechanism and failure fallback, PM-KISAN submission path not described.

## Activity 2
- a2-v3-ext-fixes (530 words): ChatGPT 87.5, 87.5, 87.5 (C1 4, C4 4, C5 4); Gemini 100, 97.5.
- Previous a2-v2-claude: ChatGPT 87.5 (single run).
- Fixes asked: typed data model (profile, fixtures, application states, mock API), source URLs for thresholds, spoken recovery for network loss, STT/TTS failure and interrupted submission.

## Activity 3
- a3-v3-ext-fixes (490 words): ChatGPT 97.78, 95.56, 100; Gemini 100, 100.
- Previous a3-v2-claude: ChatGPT 100 (single run).
- Deductions: C1 4, no population size; C5 3, A2 acceptance said "under 60 seconds" vs A3 "about ten minutes". Fixed after grading by removing the 60-second clause from A2.

## Variance
- ChatGPT: 0 to 1 point spread on A1 and A2, 4.4 points on A3 (one criterion moving one step).
- Gemini: 0 to 2.5 points, near ceiling, not discriminating.
- Differences under about 2.5 points between candidates are noise.
