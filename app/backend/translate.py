"""Pseudocode -> Python translation."""
import re

import llm

# The real function name (e.g. count_even_odd) describes the whole task, and a small model
# then emits a memorised solution instead of translating the steps written so far.
# The model sees a neutral name; the real name is restored afterwards.
NEUTRAL_NAME = "solve"

SYSTEM = """You translate a learner's pseudocode into Python 3 as the learner writes it.
The learner is still writing. The steps you receive are the steps written so far, and more steps will follow later.
Rules:
- Define exactly the function named in the signature. No other top-level code, no imports, no main block, no prints.
- Translate every step written so far, in the order given. Each step produces at least one Python statement.
- Keep one Python statement per pseudocode step where possible, and keep the learner's variable names.
- A step like "if X, do Y" is a branch with its body: write the `if` header and Y inside it.
- Only when a step opens a loop or a branch and nothing in the steps so far says what goes inside it, write `pass` as its body.
- Output only the Python code. No explanation, no comments, no markdown.

Example 1. Signature: def total_length(words):
Pseudocode written so far:
1. set total to 0
2. for each word in the list
Python:
def total_length(words):
    total = 0
    for word in words:
        pass

Example 2. Signature: def total_length(words):
Pseudocode written so far:
1. set total to 0
2. for each word in the list
3.     if the word is longer than 3 letters, add its length to total
Python:
def total_length(words):
    total = 0
    for word in words:
        if len(word) > 3:
            total += len(word)"""


def numbered_steps(pseudocode: str):
    steps = [line.rstrip() for line in pseudocode.splitlines()]
    return [(i + 1, s) for i, s in enumerate(steps) if s.strip()]


def neutral_signature(task: dict) -> str:
    return re.sub(r"^\w+", NEUTRAL_NAME, task["signature"], count=1)


def restore_name(code: str, task: dict) -> str:
    return re.sub(rf"\b{NEUTRAL_NAME}\b", task["function_name"], code)


def drop_stray_pass(code: str) -> str:
    """Remove `pass` lines from blocks that hold other statements. Small models leave one behind after
    filling a body; it does nothing, and it would otherwise be flagged as model-added code."""
    import ast
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return code
    dead = set()
    for node in ast.walk(tree):
        for field in ("body", "orelse", "finalbody"):
            block = getattr(node, field, None)
            if isinstance(block, list) and len(block) > 1:
                dead.update(n.lineno for n in block if isinstance(n, ast.Pass))
    if not dead:
        return code
    return "\n".join(l for i, l in enumerate(code.splitlines(), 1) if i not in dead) + "\n"


def translate(task: dict, pseudocode: str) -> str:
    if llm.PROVIDER == "mock":
        return task["reference_solution"]
    steps = numbered_steps(pseudocode)
    if not steps:
        return f"def {task['signature']}:\n    pass\n"
    user = (
        f"Signature: def {neutral_signature(task)}:\n\n"
        "Pseudocode written so far (indentation marks loop and branch bodies):\n"
        + "\n".join(f"{n}. {s}" for n, s in steps)
        + "\n\nPython:"
    )
    out = llm.complete(SYSTEM, user, purpose="translate")
    return drop_stray_pass(restore_name(llm.strip_code_fence(out), task))
