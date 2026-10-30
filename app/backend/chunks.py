"""Split the learner's pseudocode into chunks: one atomic operation each, quoted verbatim from its step.

Chunks are the targets of attribution. A step such as "if they match (lowercase both before checking),
continue" gives "lowercase both before checking" and "if they match, continue" as separate targets, so a
code operation can be linked to the exact phrase that asked for it, whichever step holds it.

The model proposes the split; the backend keeps only chunks whose text is found in their step, numbers
them per step (6a, 6b, ...), and gives any step left without a chunk one chunk holding the whole step.
Results are cached per pseudocode text, so repeated checks of edited code do not pay for the call again.
"""
import difflib
import re
from collections import OrderedDict

import llm

SYSTEM = """You split a learner's pseudocode into chunks for a code audit.
A chunk is one atomic operation a step asks for: one initialisation, one loop, one condition, one update, one transformation, one return.
A step with several operations gives several chunks; a step with one operation gives one chunk.
Each chunk's text is an exact substring of its step, copied verbatim, and long enough to name the operation.
A condition and the action it guards are separate chunks, and so is an operation written in parentheses.
For example "if they match (lowercase both before checking), continue" gives "lowercase both before checking", "if they match", and "continue".
Respond with JSON only: {"chunks": [{"step": <step number>, "text": "<exact substring of that step>", "kind": "<init|loop|branch|update|transform|return|other>"}, ...]}
Every step must have at least one chunk. Keep the chunks of a step in the order they appear in the step."""

KINDS = {"init", "loop", "branch", "update", "transform", "return", "other"}
_cache = OrderedDict()
_CACHE_SIZE = 64


def _as_int(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        m = re.match(r"\s*(\d+)", value)
        return int(m.group(1)) if m else None
    return None


def find_span(haystack: str, text: str):
    """Character span of `text` in `haystack`, tolerant of spacing and case differences."""
    text = str(text).strip()
    if not text:
        return None
    col = haystack.find(text)
    if col >= 0:
        return col, col + len(text)
    pattern = r"\s*".join(re.escape(ch) for ch in text if not ch.isspace())
    m = re.search(pattern, haystack, re.I)
    return (m.start(), m.end()) if m else None


_GAP = re.compile(r"^[\s,.;:()\-]*$")


def find_runs(haystack: str, text: str):
    """Spans of `text` in `haystack` as a list of runs. One run when the text is contiguous; several when
    the step interleaves another phrase, as in "if they match (lowercase both) , continue" -> "if they match", "continue".
    Words must appear in order. Returns None when they do not."""
    span = find_span(haystack, text)
    if span is not None:
        return [span]
    words = re.findall(r"\w+|[^\w\s]", str(text))
    if not words:
        return None
    pattern = r"[\s\S]*?".join(f"({re.escape(w)})" for w in words)
    m = re.search(pattern, haystack, re.I)
    if m is None:
        # The model may correct the learner's spelling ("incrememnt" -> "increment"): map each word to the
        # closest word of the step and search again.
        step_words = re.findall(r"\w+", haystack)
        mapped = []
        for w in words:
            close = difflib.get_close_matches(w, step_words, n=1, cutoff=0.75) if re.match(r"\w+$", w) else []
            mapped.append(close[0] if close else w)
        if mapped == words:
            return None
        pattern = r"[\s\S]*?".join(f"({re.escape(w)})" for w in mapped)
        m = re.search(pattern, haystack, re.I)
        if m is None:
            return None
    runs = []
    for i in range(1, len(words) + 1):
        a, b = m.span(i)
        if runs and _GAP.match(haystack[runs[-1][1]:a]):
            runs[-1] = (runs[-1][0], b)
        else:
            runs.append((a, b))
    return runs


def _letters(n: int) -> str:
    return chr(ord("a") + n) if n < 26 else f"x{n}"


def _normalise(steps, raw_chunks):
    """Keep located chunks, number them per step, and fill steps that have none."""
    by_step = {n: [] for n, _ in steps}
    text_of = dict(steps)
    for item in raw_chunks:
        if not isinstance(item, dict):
            continue
        n = _as_int(item.get("step"))
        if n not in by_step:
            continue
        runs = find_runs(text_of[n], item.get("text", ""))
        if runs is None:
            continue
        if any(c["spans"] == runs for c in by_step[n]):
            continue
        kind = str(item.get("kind", "other")).strip().lower()
        by_step[n].append(dict(step=n, text=" ".join(text_of[n][a:b] for a, b in runs), spans=runs,
                               col=runs[0][0], end_col=runs[-1][1], kind=kind if kind in KINDS else "other", synthetic=False))
    chunks = []
    for n, s in steps:
        items = _disjoint(sorted(by_step[n], key=lambda c: c["col"]), s)
        items = _with_leftover(items, s, n)
        if not items:
            stripped = s.strip()
            col = s.find(stripped)
            items = [dict(step=n, text=stripped, spans=[(col, col + len(stripped))], col=col, end_col=col + len(stripped),
                          kind="other", synthetic=True)]
        for i, c in enumerate(items):
            c["id"] = f"{n}{_letters(i)}"
            chunks.append(c)
    return chunks


def _disjoint(items, step_text):
    """Chunks of one step must not overlap, or coverage would report a phrase as missing while its container
    is linked. When one chunk contains another, the container keeps only the runs outside the inner one."""
    def minus(runs, cut):
        out = []
        for a, b in runs:
            for c, d in cut:
                if c <= a and b <= d:
                    a = b = None
                    break
                if a < c < b <= d:
                    b = c
                elif c <= a < d < b:
                    a = d
                elif a < c and d < b:
                    out.append((a, c)); a = d
            if a is not None and b is not None and a < b:
                out.append((a, b))
        trimmed = []
        for a, b in out:  # drop stray punctuation and spaces at the edges of a run
            while a < b and (step_text[a].isspace() or step_text[a] in ",;:()"):
                a += 1
            while b > a and (step_text[b - 1].isspace() or step_text[b - 1] in ",;:("):
                b -= 1
            if a < b:
                trimmed.append((a, b))
        return trimmed

    result = []
    for c in items:
        runs = [tuple(r) for r in c["spans"]]
        for other in items:
            if other is c:
                continue
            inner = [tuple(r) for r in other["spans"]]
            contains = all(any(a <= x and y <= b for a, b in runs) for x, y in inner)
            if contains and runs != inner:
                runs = minus(runs, inner)
        if not runs:
            continue
        c = dict(c, spans=[list(r) for r in runs], text=" ".join(step_text[a:b] for a, b in runs), col=runs[0][0], end_col=runs[-1][1])
        result.append(c)
    return sorted(result, key=lambda c: c["col"])


STOPWORDS = {"a", "an", "the", "and", "or", "then", "to", "of", "it", "its", "is", "are", "at", "in", "on", "by", "with",
             "for", "so", "that", "this", "also", "each", "every", "if", "else", "otherwise", "do", "be", "as", "into",
             "from", "we", "you", "should", "will", "can", "just", "now", "end"}


def _with_leftover(items, step_text, n):
    """Guard: words of the step outside every chunk form one more chunk, unless they are connectives only.
    Then every part of the pseudocode is a target, even when the model's split missed a phrase."""
    mask = [False] * len(step_text)
    for c in items:
        for a, b in c["spans"]:
            for i in range(a, b):
                mask[i] = True
    runs = []
    for m in re.finditer(r"\w+", step_text):
        if any(mask[m.start():m.end()]):
            continue
        if runs and not any(mask[runs[-1][1]:m.start()]) and re.fullmatch(r"\W*", step_text[runs[-1][1]:m.start()]):
            runs[-1] = (runs[-1][0], m.end())
        else:
            runs.append((m.start(), m.end()))
    content = []
    for a, b in runs:  # trim connectives at the edges; keep a run only if a content word remains
        words = list(re.finditer(r"\w+", step_text[a:b]))
        while words and words[0].group().lower() in STOPWORDS:
            words.pop(0)
        while words and words[-1].group().lower() in STOPWORDS:
            words.pop()
        if words and any(w.group().lower() not in STOPWORDS for w in words):
            content.append((a + words[0].start(), a + words[-1].end()))
    if not content:
        return items
    return items + [dict(step=n, text=" ".join(step_text[a:b] for a, b in content), spans=content,
                         col=content[0][0], end_col=content[-1][1], kind="other", synthetic=True)]


def uncovered(steps, chunks):
    """Words of each step outside every chunk span. For inspection: the guard that the split is complete."""
    out = {}
    for n, s in steps:
        mask = [False] * len(s)
        for c in chunks:
            if c["step"] == n:
                for a, b in c["spans"]:
                    for i in range(a, b):
                        mask[i] = True
        rest = "".join(ch if not m else " " for ch, m in zip(s, mask))
        words = [w for w in re.findall(r"[A-Za-z_]\w*", rest)]
        if words:
            out[n] = words
    return out


def chunk_steps(steps) -> list:
    """steps: [(number, text), ...] from translate.numbered_steps. Returns the chunk list (cached)."""
    key = "\n".join(f"{n}\t{s}" for n, s in steps)
    if key in _cache:
        _cache.move_to_end(key)
        return [dict(c) for c in _cache[key]]
    if not steps:
        return []
    if llm.PROVIDER == "mock":
        raw = [dict(step=n, text=s.strip(), kind="other") for n, s in steps]
    else:
        user = "Pseudocode steps:\n" + "\n".join(f"{n}. {s}" for n, s in steps)
        data = llm.extract_json(llm.complete(SYSTEM, user, json_mode=True, purpose="chunk"))
        raw = data.get("chunks", []) if isinstance(data, dict) else []
    chunks = _normalise(steps, raw)
    _cache[key] = [dict(c) for c in chunks]
    if len(_cache) > _CACHE_SIZE:
        _cache.popitem(last=False)
    return chunks
