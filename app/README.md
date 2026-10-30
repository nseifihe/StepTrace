# StepTrace app

Pseudocode on the left, live Python translation on the right, one *Attribute and test* button.

## Run

```
./run.sh openai      # default. Needs OPENAI_API_KEY in app/.env (copy .env.example); model defaults to gpt-6-luna
./run.sh mock        # no model needed; returns the task's reference solution (UI development)
./run.sh ollama      # needs `ollama serve` and `ollama pull qwen3.5:4b` (override with STEPTRACE_MODEL)
./run.sh anthropic   # needs ANTHROPIC_API_KEY; model defaults to claude-haiku-5-5
```

The `openai` provider speaks the OpenAI chat-completions API, so any compatible endpoint works by setting
`STEPTRACE_BASE_URL` and `STEPTRACE_MODEL` in `app/.env` (Z.AI's free GLM-4.5-Flash, Qwen on Alibaba Model Studio, Gemini, Groq, DeepSeek; see `.env.example`).
`STEPTRACE_EXTRA_BODY` is JSON merged into every request. When unset, thinking is off (Z.AI, DashScope) or reasoning effort is low (OpenAI)
for every call; the attribution prompt shows the whole code, which is enough context without thinking.

Open http://localhost:8000. For front-end live reload, run `npm run dev` in `frontend/` and open http://localhost:5173 (it proxies `/api` to :8000).

## Model call log

Every model call is appended as one JSON line to `app/logs/model_calls.jsonl` (ignored by git): timestamp, purpose
(`translate`, `chunk`, `attribute`, `cause`), model, the exact prompts and response, token usage, latency, and any error.
Set `STEPTRACE_LOG` in `app/.env` to another path, or to an empty value to disable it. The evaluation and the study read this file.

## Layout

- `backend/main.py` FastAPI routes: `/api/tasks`, `/api/tasks/{id}`, `/api/translate`, `/api/check`, `/api/health`.
- `backend/translate.py` pseudocode -> Python prompt.
- `backend/chunks.py` splits the pseudocode into chunks, one atomic operation each, quoted verbatim from its step (one model call, cached per pseudocode text). A condition, the action it guards, and a parenthesised operation are separate chunks. The backend keeps only chunks found in their step, makes the chunks of a step disjoint, and gives a step with no chunk one chunk holding the whole step. `/api/chunks` shows the split on its own.
- `backend/attribution.py` sends the task, the chunk list, and the generated code verbatim with line numbers in one model call (low reasoning effort on OpenAI; thinking off at temperature 0 on Z.AI and DashScope). The model answers per line with the ids of the chunks that ask for it (several allowed; none means model-added code), plus any operation inside an attributed line that no chunk asks for (for example `.lower()`), quoted exactly. Coverage is computed without a model: a chunk no line references is "no code" at chunk grain, and one small call sorts such chunks by cause (redundant, vague, control flow, dropped by the translator). Lines are the units, so `else:` and `pass` are visible; a lone `pass` inherits its header line. Every line gets a verdict, quoted operations are located for in-line marking, and the `def` line attributes to the task.
- `backend/runner.py` runs the tests in an isolated subprocess (5 s timeout) using `tasks/validate.py`.
- `backend/llm.py` provider switch (openai-compatible / ollama / anthropic / mock); reads `app/.env` at import.
- `frontend/src/` React: `PseudocodeEditor` (textarea with highlight mirror), `PythonView` (read-only rows, amber orphan blocks, hover tooltip), `Results` (tests, coverage, notices).

## Behaviour

- Translation runs 1.5 s after typing stops. Results are cached per pseudocode text.
- *Attribute and test* retranslates if the shown code is older than the pseudocode, then attributes and tests that one version.
- Editing after a check marks the result stale. Overlays disappear until the next check.
- Hover a Python line to see its source steps (blue rows) and the exact chunk phrases it implements (blue marks). Hover a pseudocode line to see the lines it produced. Unlinked lines are amber with a *Model added* tag; a model-added operation inside a linked line is marked in amber. Chunk phrases that produced no code are marked amber in the pseudocode, and a step with no linked chunk gets a *No code* tag.
- Done = all tests pass and zero orphans.
