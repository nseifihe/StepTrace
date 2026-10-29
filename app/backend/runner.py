"""Run generated code against a task's tests in a subprocess with a timeout."""
import json
import subprocess
import sys
from pathlib import Path

VALIDATE = Path(__file__).resolve().parents[2] / "tasks" / "validate.py"

CHILD = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
from validate import run_tests
payload = json.load(sys.stdin)
try:
    results = run_tests(payload["code"], payload["task"])
except Exception as e:
    results = [dict(index=i, passed=False, error=f"{type(e).__name__}: {e}", expected=t["expected"])
               for i, t in enumerate(payload["task"]["tests"])]
print(json.dumps(results))
"""


def run_tests(code: str, task: dict, timeout: float = 5.0):
    try:
        proc = subprocess.run([sys.executable, "-I", "-c", CHILD, str(VALIDATE.parent)],
                              input=json.dumps(dict(code=code, task=task)), capture_output=True,
                              text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return [dict(index=i, passed=False, error="Timeout", expected=t["expected"]) for i, t in enumerate(task["tests"])]
    if proc.returncode != 0:
        return [dict(index=i, passed=False, error=proc.stderr.strip()[-300:], expected=t["expected"])
                for i, t in enumerate(task["tests"])]
    return json.loads(proc.stdout)
