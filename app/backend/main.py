"""StepTrace backend. Run: uvicorn main:app --reload --port 8000"""
import ast

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import attribution
import chunks
import llm
import runner
import tasks
import translate

app = FastAPI(title="StepTrace")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class TranslateIn(BaseModel):
    task_id: str
    pseudocode: str


class CheckIn(BaseModel):
    task_id: str
    pseudocode: str
    code: str


def _task(task_id):
    try:
        return tasks.load_task(task_id)
    except KeyError:
        raise HTTPException(404, f"unknown task {task_id}")


@app.get("/api/health")
def health():
    return dict(provider=llm.PROVIDER, model=llm.MODEL)


@app.get("/api/tasks")
def list_tasks():
    return tasks.list_tasks()


@app.get("/api/tasks/{task_id}")
def get_task(task_id: str):
    return tasks.public_task(_task(task_id))


@app.post("/api/chunks")
def do_chunks(body: TranslateIn):
    """Split the pseudocode into chunks only; for inspecting the chunker on its own."""
    _task(body.task_id)
    from translate import numbered_steps
    steps = numbered_steps(body.pseudocode)
    try:
        chunk_list = chunks.chunk_steps(steps)
    except llm.ModelError as e:
        raise HTTPException(502, str(e))
    return dict(chunks=chunk_list, uncovered=chunks.uncovered(steps, chunk_list))


@app.post("/api/translate")
def do_translate(body: TranslateIn):
    task = _task(body.task_id)
    try:
        code = translate.translate(task, body.pseudocode)
    except llm.ModelError as e:
        raise HTTPException(502, str(e))
    try:
        ast.parse(code)
        syntax_ok = True
    except SyntaxError as e:
        syntax_ok = False
    return dict(code=code, syntax_ok=syntax_ok)


@app.post("/api/check")
def do_check(body: CheckIn):
    """Attribute and test one code version."""
    task = _task(body.task_id)
    try:
        ast.parse(body.code)
    except SyntaxError as e:
        raise HTTPException(422, f"generated code has a syntax error: {e}")
    try:
        attr = attribution.attribute(task, body.pseudocode, body.code)
    except llm.ModelError as e:
        raise HTTPException(502, str(e))
    results = runner.run_tests(body.code, task)
    # Map each failing test to the steps whose statements ran it: v1 reports steps of unmatched code only.
    return dict(tests=results, tests_passed=sum(r["passed"] for r in results), tests_total=len(results),
                attribution=attr,
                done=all(r["passed"] for r in results) and not attr["orphans"] and not attr["details"])


# Serve the built front end (app/frontend/dist) when it exists, so one process runs the whole app.
from pathlib import Path  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402

_dist = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if _dist.is_dir():
    app.mount("/", StaticFiles(directory=_dist, html=True), name="frontend")
