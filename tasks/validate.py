"""Run every task's reference solution against its tests.

Usage: python3 validate.py [tasks_dir]
Exit code 0 when all tests pass. Also usable as a library: run_tests(code, task).
"""
import json, os, sys


def normalize(value):
    """Tuples and lists compare equal (JSON has no tuples)."""
    if isinstance(value, tuple):
        return [normalize(v) for v in value]
    if isinstance(value, list):
        return [normalize(v) for v in value]
    if isinstance(value, dict):
        return {k: normalize(v) for k, v in value.items()}
    return value


def run_tests(code, task):
    """Execute `code`, call task['function_name'] on each test. Returns list of result dicts."""
    namespace = {}
    exec(code, namespace)
    fn = namespace[task["function_name"]]
    results = []
    for i, test in enumerate(task["tests"]):
        try:
            got = fn(*test["args"])
            passed = normalize(got) == normalize(test["expected"])
            results.append(dict(index=i, passed=passed, got=normalize(got), expected=test["expected"]))
        except Exception as e:  # noqa: BLE001
            results.append(dict(index=i, passed=False, error=f"{type(e).__name__}: {e}", expected=test["expected"]))
    return results


def main(tasks_dir):
    index = json.load(open(os.path.join(tasks_dir, "index.json")))
    all_ok = True
    for entry in index:
        task = json.load(open(os.path.join(tasks_dir, entry["file"])))
        assert task["examples"] and all(e in task["tests"] for e in task["examples"]), f"{task['id']}: examples must be a subset of tests"
        assert len(task["reference_pseudocode"]) >= 4, f"{task['id']}: too few pseudocode steps"
        results = run_tests(task["reference_solution"], task)
        n_pass = sum(r["passed"] for r in results)
        ok = n_pass == len(results)
        all_ok &= ok
        print(f"{'ok ' if ok else 'FAIL'} {task['id']:<20} {n_pass}/{len(results)} tests, {len(task['reference_pseudocode'])} steps")
        for r in results:
            if not r["passed"]:
                print("     ", r)
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)))
