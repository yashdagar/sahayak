# Loop 4: persona-free Activity 1 candidates

Generation prompt: prompts/generate-idea.md. Each eval run in a fresh chat with prompts/evaluator.md.

- a1-v4-claude (485 words): ChatGPT 97.5 (C1-C4 5, C5 4, top 5%), Gemini 100 (top 5%). Mean 98.75. SELECTED.
- a1-v4-chatgpt (474 words, after one trim request; first draft was 612): ChatGPT 95 (C5 3, strong), Gemini 100 (top 5%). Mean 97.5.
- a1-v4-gemini-a (486 words): ChatGPT 95 (C5 3, top 5%), Gemini 100 (top 5%). Mean 97.5.
- a1-v4-gemini-b: 547 words, over limit, not evaluated.
- Baseline a1-v3-persona: ChatGPT 95, Gemini 100.

Gemini errored twice ("Sorry, something went wrong"); reruns in fresh chats used.

Open feedback on the winner:
- ChatGPT C5: portal autofill mechanism (WebView vs API) and fallback when blocked; OCR/QR capture detail; SMS consent depends on portal message format.
- Gemini: the Android "Allow" dialog and keypad still need reading; say Sahayak speaks which button to tap. How a non-literate user aligns documents for scanning.
