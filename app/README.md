# StepTrace app

Pseudocode on the left, live Python translation on the right, one *Attribute and test* button.

## Run

```
./run.sh openai      # default. Needs STEPTRACE_API_KEY in app/.env (copy .env.example); defaults to Z.AI's free glm-4.5-flash
./run.sh mock        # no model needed; returns the task's reference solution (UI development)
./run.sh ollama      # needs `ollama serve` and `ollama pull qwen3.5:4b` (override with STEPTRACE_MODEL)
./run.sh anthropic   # needs ANTHROPIC_API_KEY; model defaults to claude-haiku-5-5
```

The `openai` provider speaks the OpenAI chat-completions API, so any compatible endpoint works by setting
`STEPTRACE_BASE_URL` and `STEPTRACE_MODEL` in `app/.env` (Qwen on Alibaba Model Studio, OpenAI, Gemini, Groq, DeepSeek; see `.env.example`).
`STEPTRACE_EXTRA_BODY` is JSON merged into every request. When unset, thinking is off (Z.AI, DashScope) or reasoning effort is low (OpenAI)
for every call; the attribution prompt shows the whole code, which is enough context without thinking.

Open http://localhost:8000. For front-end live reload, run `npm run dev` in `frontend/` and open http://localhost:5173 (it proxies `/api` to :8000).

## Layout

- `backend/main.py` FastAPI routes: `/api/tasks`, `/api/tasks/{id}`, `/api/translate`, `/api/check`, `/api/health`.
- `backend/translate.py` pseudocode -> Python prompt.
- `backend/attribution.py` sends the task, the numbered pseudocode, and the generated code verbatim with line numbers in one model call (thinking off). The model answers per line: the step that asks for it, or null for model-added code, plus any operation inside an attributed line that no step mentions (for example `.lower()` inside `if letter.lower() in "aeiou":`), quoted exactly. Lines are the units, so `else:` and `pass` are visible and can be linked to the learner's step. The backend keeps the guarantees: every line gets a verdict (a skipped line counts as unmatched), quoted operations are located in the line for in-line marking, and the `def` line attributes to the task.
- `backend/runner.py` runs the tests in an isolated subprocess (5 s timeout) using `tasks/validate.py`.
- `backend/llm.py` provider switch (openai-compatible / ollama / anthropic / mock); reads `app/.env` at import.
- `frontend/src/` React: `PseudocodeEditor` (textarea with highlight mirror), `PythonView` (read-only rows, amber orphan blocks, hover tooltip), `Results` (tests, coverage, notices).

## Behaviour

- Translation runs 1.5 s after typing stops. Results are cached per pseudocode text.
- *Attribute and test* retranslates if the shown code is older than the pseudocode, then attributes and tests that one version.
- Editing after a check marks the result stale. Overlays disappear until the next check.
- Hover a Python line to see its source step (blue). Hover a pseudocode line to see the statements it produced. Orphans are amber with a *Model added* tag. Steps that produced no code get a *No code* tag.
- Done = all tests pass and zero orphans.
