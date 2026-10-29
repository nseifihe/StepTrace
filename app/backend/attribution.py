"""Attribute each line of the generated Python to a pseudocode step (or none), in one model call.

The model sees the task, the numbered pseudocode steps, and the generated code verbatim with line
numbers and indentation. It answers per line number: which step asks for the line, or null when no
step does (model-added code). For an attributed line it may also quote an operation inside the line
that no step mentions (for example `.lower()`), which is reported as a model-added detail. The check
runs against all steps, because the learner may put a comparison and its case handling in different steps.

Lines, not AST nodes, are the units, so `else:`, `elif`, and `pass` are visible to the model and can
be linked to the learner's step. The AST is used only to locate quoted spans and to validate syntax.
The def line is scaffolding and attributes to the task.
"""
import re

import llm

SYSTEM = """You audit a Python function that was generated from a learner's pseudocode.
You receive the task, the learner's numbered pseudocode steps, and the generated Python with line numbers.
For every Python line except the def line, decide which pseudocode step asks for it.
A line is attributed to a step only if that step, read literally, asks for it.
If no step asks for the line, the model added it on its own: attribute it to null, even if the task needs it.
For an attributed line, also list any operation inside it that no step mentions, such as a case conversion,
removing spaces, a type conversion, or an extra condition. An operation that another step asks for is not listed.
Quote each one exactly as it appears in the line.
Respond with JSON only:
{"lines": [{"line": <line number>, "step": <step number or null>, "reason": "<short>",
            "extra": [{"text": "<exact substring of the line>", "reason": "<short>"}]}, ...]}
Include every line number exactly once."""


def line_units(code: str):
    """One unit per non-blank line. The first line is the def and attributes to the task."""
    units = []
    for i, line in enumerate(code.splitlines(), 1):
        if not line.strip():
            continue
        kind = "FunctionDef" if line.lstrip().startswith("def ") else "Line"
        units.append(dict(id=len(units) + 1, lineno=i, end_lineno=i, kind=kind, text=line.strip(), raw=line))
    return units


def _as_int(value):
    """Coerce a model-supplied number to int. Small models echo labels: "[2]", [2], "2| x = 0"."""
    if isinstance(value, list) and len(value) == 1:
        value = value[0]
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        m = re.match(r"\s*\[?\s*(\d+)", value)
        return int(m.group(1)) if m else None
    return None


_OPERATION = re.compile(r"\w\s*\(|\b(and|or|not)\b")


def _is_operation(text: str) -> bool:
    """Only calls and boolean conditions count as model-added details. Arithmetic and comparisons such as
    `num % 2 == 0` are the literal meaning of a step like "if the number is even", and models quote them anyway."""
    return bool(_OPERATION.search(text))


def _find_span(raw_line: str, text: str):
    """Character span of a quoted operation inside the line, tolerant of spacing differences."""
    text = str(text).strip()
    if not text:
        return None
    col = raw_line.find(text)
    if col >= 0:
        return col, col + len(text)
    pattern = r"\s*".join(re.escape(ch) for ch in text if not ch.isspace())
    m = re.search(pattern, raw_line)
    return (m.start(), m.end()) if m else None


def _indent(raw: str) -> int:
    return len(raw) - len(raw.lstrip())


def _inherit_lone_pass(units):
    """A `pass` is the placeholder for an empty block, so it carries its header's attribution
    (`else:` linked to "otherwise do nothing" keeps its `pass` linked; a model-added `if` keeps its `pass` flagged).
    Models answer inconsistently on a bare `pass`, so this is decided here, from indentation alone."""
    for i, u in enumerate(units):
        if u["text"] != "pass":
            continue
        header = next((h for h in reversed(units[:i]) if _indent(h["raw"]) < _indent(u["raw"])), None)
        if header is None or header["step"] == "task" or not header["text"].endswith(":"):
            continue
        u["step"], u["reason"], u["parts"] = header["step"], header["reason"] or "Empty body of the line above.", []


def attribute(task: dict, pseudocode: str, code: str) -> dict:
    from translate import numbered_steps
    steps = numbered_steps(pseudocode)
    units = line_units(code)
    valid_steps = {n for n, _ in steps}

    for u in units:
        u["step"], u["reason"], u["parts"] = None, "", []
        if u["kind"] == "FunctionDef":
            u["step"], u["reason"] = "task", "Function signature comes from the task."
    pending = [u for u in units if u["step"] != "task"]

    if pending and steps:
        if llm.PROVIDER == "mock":
            # Offline stand-in: attribute lines to steps in order, leaving the tail unmatched.
            for i, u in enumerate(pending):
                u["step"] = steps[i][0] if i < len(steps) else None
                u["reason"] = "mock attribution"
        else:
            user = (
                f"Task: {task['title']}\n{task['description']}\n\nPseudocode steps:\n"
                + "\n".join(f"{n}. {s}" for n, s in steps)
                + "\n\nPython (line number | code):\n"
                + "\n".join(f"{u['lineno']}| {u['raw']}" for u in units)
            )
            # Thinking off: with the whole code in view the model judges well without it, and on free
            # tiers thinking runs past a minute and trips rate limits.
            raw = llm.complete(SYSTEM, user, json_mode=True)
            data = llm.extract_json(raw)
            by_line = {u["lineno"]: u for u in pending}
            answered = set()
            for item in data.get("lines", []) if isinstance(data, dict) else []:
                u = by_line.get(_as_int(item.get("line")))
                if u is None or u["lineno"] in answered:
                    continue
                answered.add(u["lineno"])
                step = _as_int(item.get("step"))
                u["step"] = step if step in valid_steps else None
                u["reason"] = str(item.get("reason", ""))
                if u["step"] is None:
                    continue  # the whole line is already flagged; extras inside it add nothing
                for extra in item.get("extra") or []:
                    if not isinstance(extra, dict):
                        continue
                    span = _find_span(u["raw"], extra.get("text", ""))
                    if span is None or not _is_operation(u["raw"][span[0]:span[1]]):
                        continue
                    u["parts"].append(dict(id=len(u["parts"]) + 1, text=u["raw"][span[0]:span[1]],
                                           col=span[0], end_col=span[1], asked=False,
                                           reason=str(extra.get("reason", ""))))
            for u in pending:  # anything the model skipped is unmatched
                if u["lineno"] not in answered:
                    u["reason"] = "No attribution returned by the model."
            _inherit_lone_pass(units)

    for u in units:
        u.pop("raw")

    learner_units = [u for u in units if u["step"] != "task"]
    linked = [u for u in learner_units if u["step"] is not None]
    used_steps = {u["step"] for u in linked}
    dead_steps = [n for n, _ in steps if n not in used_steps]
    orphans = [u["id"] for u in learner_units if u["step"] is None]
    details = [dict(statement=u["id"], lineno=u["lineno"], step=u["step"], **p)
               for u in units for p in u["parts"] if not p["asked"]]
    return dict(
        statements=units,
        steps=[dict(n=n, text=s) for n, s in steps],
        statements_linked=len(linked), statements_total=len(learner_units),
        steps_linked=len(steps) - len(dead_steps), steps_total=len(steps),
        orphans=orphans, dead_steps=dead_steps,
        details=details, details_total=len(details),
    )
