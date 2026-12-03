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
(`translate`, `chunk`, `attribute`, `cause`, `decisions`, `explain`), model, the exact prompts and response, token usage, latency, and any error.
Set `STEPTRACE_LOG` in `app/.env` to another path, or to an empty value to disable it. The evaluation and the study read this file.

## Layout

- `backend/main.py` FastAPI routes: `/api/tasks`, `/api/tasks/{id}`, `/api/translate`, `/api/check`, `/api/explain`, `/api/health`.
- `backend/translate.py` pseudocode -> Python prompt. The model does not see the task description, and it sees a neutral function name (`solve`); with the task in view it wrote the whole solution from one unfinished step. It may still add code that the written steps need (a start value, a return); the check flags that code.
- `backend/decisions.py` key decisions. Each task lists a few decisions that matter (`key_decisions` in the task file). One model call per check classifies each one as stated, vague (a step points at it but the model chose the content), missing (no step; the model added it), or absent (the code does not make it). The verdict is then made to agree with the attribution: lines that no chunk asks for are missing, and linked lines are never missing. `/api/explain` is the tutor: the learner explains why a vague or missing decision is necessary, and one model call accepts the answer or returns a hint. The reference reason and `must_state` never leave the server.
- `backend/chunks.py` splits the pseudocode into chunks, one atomic operation each, quoted verbatim from its step (one model call, cached per pseudocode text). A condition, the action it guards, and a parenthesised operation are separate chunks. The backend keeps only chunks found in their step, makes the chunks of a step disjoint, and gives a step with no chunk one chunk holding the whole step. `/api/chunks` shows the split on its own.
- `backend/attribution.py` sends the task, the chunk list, and the generated code verbatim with line numbers in one model call (low reasoning effort on OpenAI; thinking off at temperature 0 on Z.AI and DashScope). The model answers per line with the ids of the chunks that ask for it (several allowed; none means model-added code), plus any operation inside an attributed line that no chunk asks for (for example `.lower()`), quoted exactly. Coverage is computed without a model: a chunk no line references is "no code" at chunk grain, and one small call sorts such chunks by cause (redundant, vague, control flow, dropped by the translator). Lines are the units, so `else:` and `pass` are visible; a lone `pass` inherits its header line. Every line gets a verdict, quoted operations are located for in-line marking, and the `def` line attributes to the task.
- `backend/runner.py` runs the tests in an isolated subprocess (5 s timeout) using `tasks/validate.py`.
- `backend/llm.py` provider switch (openai-compatible / ollama / anthropic / mock); reads `app/.env` at import.
- `frontend/src/` React: `PseudocodeEditor` (textarea with highlight mirror), `PythonView` (read-only rows, amber orphan blocks, hover tooltip), `Results` (tests, coverage, notices), `Decisions` (the model's decisions, each with an explain-why exchange).

## Behaviour

- Translation runs 1.5 s after typing stops. Results are cached per pseudocode text.
- *Attribute and test* retranslates if the shown code is older than the pseudocode, then attributes and tests that one version.
- Editing after a check marks the result stale. Overlays disappear until the next check.
- Hover a Python line to see its source steps (blue rows) and the exact chunk phrases it implements (blue marks). Hover a pseudocode line to see the lines it produced. Unlinked lines are amber with a *Model added* tag; a model-added operation inside a linked line is marked in amber. Chunk phrases that produced no code are marked amber in the pseudocode, and a step with no linked chunk gets a *No code* tag.
- A vague key decision marks its lines purple with a *Model decided* tag. Purple is used for this flag only, so it is not confused with amber *Model added*. A legend under the editors (`Legend.jsx`, collapsible) states what each flag means. Each vague or missing decision opens a card below the results, in the colour and with the tag of its flag (purple *Model decided*, amber *Model added*): the learner explains why the decision is necessary, and the tutor accepts or gives a hint. The answer must give a reason; a bare correct value is not enough. The learner has three answers. When the third one fails, the tutor gives the reason and the card closes as *Reason given by the tutor* (grey, not green). A decision that was raised once stays open until it is explained, even if a later pseudocode edit states it, because the check already showed what the model chose.
- Done = all tests pass, zero orphans, zero model-added details, and every raised decision closed (explained by the learner, or revealed by the tutor).
- A checklist under the editors (`Checklist.jsx`) shows the three conditions of Done and their state after the last check: all tests pass, no *Model added* line or detail left, every model decision explained. The legend says per flag whether it is required; *No code* and *Linked* are not.
- The *Next task* button is greyed out until the task is done and the check is current. Then it turns green and opens the next task in the list.
- After a front end change, run `npm run build` in `frontend/` and reload the page; `run.sh` builds only when `dist/` is missing.
