"""Attribute each line of the generated Python to the pseudocode chunks that asked for it, in one model call.

The pseudocode is first split into chunks (see chunks.py): one atomic operation each, quoted verbatim
from its step. The model then sees the task, the chunk list, and the generated code verbatim with line
numbers, and answers per line: the ids of the chunks that ask for the line (several allowed), or none
when no chunk does (model-added code). For an attributed line it may also quote an operation inside
the line that no chunk asks for (for example `.lower()`), reported as a model-added detail with its span.

Coverage is computed here, without a model: a chunk no line references is "no code" at chunk grain.
When such chunks exist, one more small call sorts them by cause (redundant, vague, control flow, or
dropped by the translator), because each cause calls for different feedback.

Lines, not AST nodes, are the units, so `else:`, `elif`, and `pass` are visible to the model. The AST is
used only to validate syntax (in main.py). The def line is scaffolding and attributes to the task, unless a step
defines the function itself ("define a function that takes a list"); then the def line is that step's code.
"""
import re

import chunks as chunker
import llm

SYSTEM = """You audit a Python function that was generated from a learner's pseudocode.
You receive the task, the learner's pseudocode steps, each split into chunks (one operation per chunk, with an id such as 6a),
and the generated Python with line numbers.
For every Python line except the def line, list the ids of the chunks that ask for it. A line may implement several chunks,
and a chunk may be implemented by several lines.
A step that only defines or names the function (its name and parameters) is implemented by the def line: do not list its chunks
for other lines, unless a chunk of it asks for an operation of its own, such as a return.
List a chunk only if it, read literally, asks for the line. If no chunk asks for the line, the model added it on its own:
give an empty list, even if the task needs it.
For an attributed line, also list any operation inside it that no chunk asks for, such as a case conversion, removing spaces,
a type conversion, or an extra condition. Quote each one exactly as it appears in the line.
Respond with JSON only:
{"lines": [{"line": <line number>, "chunks": ["<id>", ...], "reason": "<short>",
            "extra": [{"text": "<exact substring of the line>", "reason": "<short>"}]}, ...]}
Include every line number exactly once."""

CAUSE_SYSTEM = """A learner's pseudocode was split into chunks and translated to Python. Some chunks match no line of the code.
Give the cause of each unmatched chunk:
"redundant": another chunk already asks for the same operation;
"vague": too unclear to translate into code;
"control_flow": realised by the structure of the code with no line of its own, such as "continue" at the end of a branch;
"dropped": clear and needed, but the translation left it out.
Respond with JSON only: {"chunks": [{"id": "<id>", "cause": "<redundant|vague|control_flow|dropped>", "reason": "<short>"}, ...]}"""

CAUSES = {"redundant", "vague", "control_flow", "dropped"}
_OPERATION = re.compile(r"\w\s*\(|\b(and|or|not)\b")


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


def _chunk_ids(value, valid):
    """Normalise a model-supplied chunk id list: "6a", " 6A ", ["6a"], or a comma string."""
    if value is None:
        return []
    if isinstance(value, str):
        value = re.split(r"[,\s]+", value)
    out = []
    for v in value if isinstance(value, list) else []:
        v = str(v).strip().lower()
        if v in valid and v not in out:
            out.append(v)
    return out


def _is_operation(text: str) -> bool:
    """Only calls and boolean conditions count as model-added details. Arithmetic and comparisons such as
    `num % 2 == 0` are the literal meaning of a step like "if the number is even", and models quote them anyway."""
    return bool(_OPERATION.search(text))


def _indent(raw: str) -> int:
    return len(raw) - len(raw.lstrip())


_SIGNATURE_STEP = re.compile(
    r"\b(define|def|declare|create|write|make|start|begin|implement)\b[^.;]*\b(function|method|procedure)\b"
    r"|\b(function|method|procedure)\b[^.;]*\b(called|named|takes|taking|with)\b"
    r"|^\s*(def\s+)?[A-Za-z_]\w*\s*\([^)]*\)\s*:?\s*$",
    re.I,
)


def is_signature_step(text: str, task: dict) -> bool:
    """True for a step that defines or names the function: "define a function count_even_odd that takes a list",
    "def solve(numbers):". The def line implements such a step, so it must not count as a step with no code."""
    t = text.strip()
    if _SIGNATURE_STEP.search(t):
        return True
    name = task.get("function_name", "")
    return bool(name) and re.search(rf"\b{re.escape(name)}\b", t) is not None and \
        re.search(r"\b(def|define|function|method|takes|input|parameter|argument)\b", t, re.I) is not None


def _link_signature(units, sig_steps, chunk_list, by_id):
    """Link the def line to the chunks of the steps that define the function. A chunk of such a step that another
    line already claims (for example "returns the pair") stays with that line."""
    head = next((u for u in units if u["kind"] == "FunctionDef"), None)
    if head is None or not sig_steps:
        return
    claimed = {cid for u in units if u is not head for cid in u["chunks"]}
    own = [c["id"] for c in chunk_list if c["step"] in sig_steps]
    free = [cid for cid in own if cid not in claimed]
    if not own:
        return
    _set_links(head, free or own, by_id)
    head["reason"] = "The step defines the function; the def line is its code."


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
        u["chunks"], u["steps"], u["step"] = list(header["chunks"]), list(header["steps"]), header["step"]
        u["reason"], u["parts"] = header["reason"] or "Empty body of the line above.", []


def _inherit_else(units, by_id):
    """An `else:` line exists only to hold its body, and the learner rarely writes a phrase for it. When the model
    leaves it unlinked but its body lines are linked, it inherits their chunks. A body with no links keeps the
    `else:` flagged, which is the model-added branch case."""
    for i, u in enumerate(units):
        if u["text"] != "else:" or u["chunks"]:
            continue
        body_chunks = []
        for v in units[i + 1:]:
            if _indent(v["raw"]) <= _indent(u["raw"]):
                break
            body_chunks += [c for c in v["chunks"] if c not in body_chunks]
        if body_chunks:
            _set_links(u, body_chunks, by_id)
            u["reason"] = "Holds the lines below, which the steps ask for."


def _set_links(u, chunk_ids, by_id):
    u["chunks"] = chunk_ids
    u["steps"] = sorted({by_id[c]["step"] for c in chunk_ids})
    u["step"] = u["steps"][0] if u["steps"] else None


def _classify_dead(chunk_list, dead_ids, code):
    """One small call: why did these chunks produce no code? Sets cause/cause_reason on them in place."""
    by_id = {c["id"]: c for c in chunk_list}
    for cid in dead_ids:
        by_id[cid]["cause"], by_id[cid]["cause_reason"] = "unknown", ""
    if not dead_ids or llm.PROVIDER == "mock":
        return
    user = (
        "Pseudocode chunks (* = matched no line):\n"
        + "\n".join(f"{'* ' if c['id'] in dead_ids else '  '}{c['id']} (step {c['step']}): {c['text']}" for c in chunk_list)
        + "\n\nPython:\n" + code.rstrip()
        + "\n\nUnmatched chunk ids: " + ", ".join(dead_ids)
    )
    try:
        data = llm.extract_json(llm.complete(CAUSE_SYSTEM, user, json_mode=True, purpose="cause"))
    except llm.ModelError:
        return  # the coverage result stands on its own; the cause is a refinement
    for item in data.get("chunks", []) if isinstance(data, dict) else []:
        if not isinstance(item, dict):
            continue
        cid = str(item.get("id", "")).strip().lower()
        if cid in dead_ids:
            cause = str(item.get("cause", "")).strip().lower()
            by_id[cid]["cause"] = cause if cause in CAUSES else "unknown"
            by_id[cid]["cause_reason"] = str(item.get("reason", ""))


def attribute(task: dict, pseudocode: str, code: str) -> dict:
    from translate import numbered_steps
    steps = numbered_steps(pseudocode)
    chunk_list = chunker.chunk_steps(steps)
    by_id = {c["id"]: c for c in chunk_list}
    units = line_units(code)

    for u in units:
        u["chunks"], u["steps"], u["step"], u["reason"], u["parts"] = [], [], None, "", []
        if u["kind"] == "FunctionDef":
            u["step"], u["reason"] = "task", "Function signature comes from the task."
    pending = [u for u in units if u["step"] != "task"]
    sig_steps = [n for n, text in steps if is_signature_step(text, task)]

    if pending and chunk_list:
        if llm.PROVIDER == "mock":
            # Offline stand-in: attribute lines to chunks in order, leaving the tail unmatched.
            body_chunks = [c for c in chunk_list if c["step"] not in sig_steps]
            for i, u in enumerate(pending):
                if i < len(body_chunks):
                    _set_links(u, [body_chunks[i]["id"]], by_id)
                u["reason"] = "mock attribution"
        else:
            # Chunks are listed under their step, so a short chunk such as "increment" keeps its context.
            steps_block = []
            for n, text in steps:
                steps_block.append(f"Step {n}: {text.strip()}")
                steps_block += [f"    {c['id']}: {c['text']}" for c in chunk_list if c["step"] == n]
            user = (
                f"Task: {task['title']}\n{task['description']}\n\nPseudocode steps and their chunks (attribute to chunk ids):\n"
                + "\n".join(steps_block)
                + "\n\nPython (line number | code):\n"
                + "\n".join(f"{u['lineno']}| {u['raw']}" for u in units)
            )
            # Thinking off: with the whole code in view the model judges well without it, and on free
            # tiers thinking runs past a minute and trips rate limits.
            data = llm.extract_json(llm.complete(SYSTEM, user, json_mode=True, purpose="attribute"))
            by_line = {u["lineno"]: u for u in pending}
            answered = set()
            for item in data.get("lines", []) if isinstance(data, dict) else []:
                if not isinstance(item, dict):
                    continue
                u = by_line.get(_as_int(item.get("line")))
                if u is None or u["lineno"] in answered:
                    continue
                answered.add(u["lineno"])
                _set_links(u, _chunk_ids(item.get("chunks"), by_id), by_id)
                u["reason"] = str(item.get("reason", ""))
                if not u["chunks"]:
                    continue  # the whole line is already flagged; extras inside it add nothing
                for extra in item.get("extra") or []:
                    if not isinstance(extra, dict):
                        continue
                    span = chunker.find_span(u["raw"], extra.get("text", ""))
                    if span is None or not _is_operation(u["raw"][span[0]:span[1]]):
                        continue
                    u["parts"].append(dict(id=len(u["parts"]) + 1, text=u["raw"][span[0]:span[1]],
                                           col=span[0], end_col=span[1], asked=False,
                                           reason=str(extra.get("reason", ""))))
            for u in pending:  # anything the model skipped is unmatched
                if u["lineno"] not in answered:
                    u["reason"] = "No attribution returned by the model."
            _inherit_else(units, by_id)
            _inherit_lone_pass(units)
    _link_signature(units, sig_steps, chunk_list, by_id)

    for u in units:
        u.pop("raw")

    learner_units = [u for u in units if u["step"] != "task"]
    linked = [u for u in learner_units if u["chunks"]]
    used_chunks = {cid for u in linked for cid in u["chunks"]}
    for c in chunk_list:
        c["linked"] = c["id"] in used_chunks
        c["spans"] = [list(sp) for sp in c["spans"]]
    dead_chunks = [c["id"] for c in chunk_list if not c["linked"]]
    _classify_dead(chunk_list, dead_chunks, code)
    used_steps = {c["step"] for c in chunk_list if c["linked"]}
    dead_steps = [n for n, _ in steps if n not in used_steps]
    orphans = [u["id"] for u in learner_units if not u["chunks"]]
    details = [dict(statement=u["id"], lineno=u["lineno"], step=u["step"], **p)
               for u in units for p in u["parts"] if not p["asked"]]
    return dict(
        statements=units,
        steps=[dict(n=n, text=s) for n, s in steps],
        chunks=chunk_list,
        statements_linked=len(linked), statements_total=len(learner_units),
        steps_linked=len(steps) - len(dead_steps), steps_total=len(steps),
        chunks_linked=len(chunk_list) - len(dead_chunks), chunks_total=len(chunk_list),
        orphans=orphans, dead_steps=dead_steps, dead_chunks=dead_chunks,
        details=details, details_total=len(details),
    )
