"""Load the task library from ../../tasks."""
import json
from pathlib import Path

TASKS_DIR = Path(__file__).resolve().parents[2] / "tasks"


def list_tasks():
    return json.loads((TASKS_DIR / "index.json").read_text())


def load_task(task_id: str) -> dict:
    path = TASKS_DIR / f"{task_id}.json"
    if not path.is_file() or path.resolve().parent != TASKS_DIR.resolve():
        raise KeyError(task_id)
    return json.loads(path.read_text())


def public_task(task: dict) -> dict:
    """The learner-facing view: no reference solution, no omission hooks."""
    return {k: task[k] for k in ("id", "title", "description", "function_name", "signature", "examples", "tests")}
