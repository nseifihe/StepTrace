# Project direction notes

Working title: StepTrace. Pseudocode-first programming exercises with real-time LLM translation to Python and a learner-initiated attribution-and-test pass.

## 1. Motivation

1. **The value of hand-writing syntax is dropping.** LLMs now produce correct code for CS1-scale tasks reliably. Be careful with the strong version of this claim ("writing code is no longer important"); it is contested and a reviewer will push back. Safer framing: the *relative* value of syntax fluency vs. problem decomposition is shifting, and curricula are starting to respond (Denny et al. 2024; Prather et al. 2024 "Widening Gap").
2. **Algorithmic thinking still matters.** Decomposition, sequencing, choosing data structures, reasoning about conditions and loops. These are what instructors say they want students to keep even if the LLM writes the Python.
3. **Pseudocode forces algorithmic thinking.** Writing the steps in your own words without syntax means you cannot hide behind autocomplete or copy-paste. Pseudocode-first is an old pedagogy (pre-LLM), but it was never *executable*, so students got no feedback on it until they translated it by hand.

## 2. The idea

1. Learner is given a task (description + input/output examples + test suite, Prompt Problems style).
2. Learner writes **pseudocode** in the left pane as plain-language steps.
3. **In real time** (debounced after typing pauses), an LLM translates the pseudocode to Python in the right pane. Translation should be incremental and line-stable where possible: retranslate only the edited step and its dependents so the learner sees what their edit changed rather than a rewritten file.
4. Learner presses **Attribute and test**. One attribution pass maps every generated statement to the pseudocode span that produced it (or null), and the test suite runs on that same code version.
5. Results appear below the editors: test outcomes, "N of M statements linked", "N of M steps linked", and model-added statements highlighted in amber. Hovering a statement highlights its source pseudocode span; failing tests are traced to the responsible step.
6. Learner revises the pseudocode, watches the Python update live, and must re-run Attribute and test; prior results are tied to the version they checked.

Design decision (made): **live translation, on-demand attribution**.
- Live translation gives the continuous dual-view (connects to live programming and dual-modality editors); learners see each step become syntax as they type.
- Attribution runs only on Attribute and test, not continuously. Why: attribution on a half-typed algorithm is noisy and costly, and a deliberate check-point makes the learner commit to a full algorithm before judging coverage. It also keeps test results and attribution consistent on one code version.
- Cost: live translation must feel responsive and must not rewrite untouched code. Fallback if that cannot be achieved: translate on Attribute and test as well.
- Risk: learners may write Python-with-typos instead of pseudocode because they can see the Python. Mitigation: instructions and examples; optionally reject lines that parse as valid Python.

## 3. Why is learning the pseudocode -> code link relevant?

This is the question the proposal has to answer, because without it the attribution view is decoration. Five arguments, strongest first:

1. **Debugging in the representation you wrote.** The test failures are in Python, but the student edits pseudocode. Without attribution they are debugging code they did not write and may not be able to read (Kazemitabaar et al. 2025: beginners struggle to understand LLM-generated code). Attribution maps a failing test back to the responsible step so the fix happens in the student's own representation.
2. **Unattributed lines reveal under-specified steps.** If the Python has lines that map to *no* pseudocode line, the LLM filled a gap the student left (an uninitialised variable, a missing edge case, an implicit loop). That is direct feedback on the student's decomposition, which is the algorithmic-thinking skill we care about. Conversely, one pseudocode line exploding into 15 Python lines signals the step was too coarse. Attribution calibrates the student's sense of what "one step" is.
3. **Intent-vs-output verification.** The LLM may interpret ambiguous pseudocode differently than intended. Attribution gives the student an entry point to check "did it do what I meant for *this* step" without reading the whole program. This is the verification behaviour the over-reliance literature says novices lack (RelianceScope 2026; Thinking Less, Trusting More 2026).
4. **Incidental syntax learning via subgoal labelling.** Worked-example research (Catrambone 1998; Margulieux & Catrambone 2016) shows that labelling which chunk of a solution serves which subgoal improves learning and transfer. Attribution turns every generated program into a worked example whose subgoal labels the student authored. Students still see Python, just always in the context of a step they already understand.
5. **Building a mental model of the translation.** Over time, students learn which pseudocode phrasings reliably become which constructs. This is the "learning to prompt" argument from earlier, reframed: it is not prompt engineering, it is learning the mapping from algorithm to implementation.

Arguments 1 and 2 are the ones to lead with; they tie attribution directly to the test loop and to algorithmic thinking rather than to syntax.

## 4. What has been done

### LLM exercises for novices
- **Prompt Problems / Promptly** (Denny et al., SIGCSE 2024; arXiv 2307.16364). Student writes a natural-language prompt, LLM generates code, tests run, student revises prompt. Explicitly motivated by "shift from syntax to problem solving". **Closest prior work.** Differences: free-prose prompt (we use pseudocode), no view of how prompt became code (we add attribution).
- **Interactions with Prompt Problems** (arXiv 2401.10759); **Integrating NL prompting tasks in CS1** (arXiv 2410.03063); **Multilingual prompting** (arXiv 2412.12800); **Prompt Programming platform** (arXiv 2503.04267). Extensions of the above; none shows attribution.
- **Student mistakes and debugging in NL programming tasks** (ICER 2025, doi 10.1145/3765964.3811639). Shows students debug prompts by trial and error. Supports our argument 1.
- **CodeAid** (Kazemitabaar et al., CHI 2024). Classroom LLM assistant with hover-per-line explanations, no solutions. Line-level explanation exists, but tied to code only, not to anything the student wrote.
- **Coding Steps** (Kazemitabaar et al., Koli 2023). How novices use code generators in CS1 tasks.

### Linking natural language to code
- **CoLadder** (UIST 2024, doi 10.1145/3654777.3676357). Hierarchical prompt blocks, each linked to a code segment; user edits blocks to manipulate code. **Must position against.** Differences: user authors the hierarchy explicitly; targets experienced programmers (N=12); goal is control over generation, not learning.
- **Sketch Then Generate** (arXiv 2405.03998). Language-oriented code sketches, incremental feedback. Productivity-oriented.
- **NeuroSync** (arXiv 2508.02823). Exposes and lets the user edit the LLM's understanding of intent.
- **Code Semantic Zooming** (arXiv 2510.06452). Code viewed at multiple abstraction levels. Adjacent; not a learning tool.
- **ContextCite** (arXiv 2409.00729). General method for attributing output spans to input spans. Candidate implementation for the attribution step, or a cross-check on LLM-self-reported mapping.

### Pseudocode and dual representations in CS education (pre-LLM)
- Dual-modality blocks/text editors: Weintrop & Wilensky; Pencil Code; BlockPy. Seeing two representations side by side helps learn the second.
- Frame-based editing (Kölling, Stride).
- Pseudocode-as-intermediate for LLM code translation (arXiv 2510.00920): evidence pseudocode is a good intermediate representation, from the model side.

### Learning theory
- Subgoal labelling in worked examples (Catrambone 1998; Margulieux, Guzdial, Catrambone 2012/2016).
- Over-reliance and verification: Widening Gap (arXiv 2405.17739); RelianceScope (arXiv 2602.16251); Thinking Less, Trusting More (arXiv 2601.22430); Cognitive engagement design space (arXiv 2410.08922).
- Beginners struggle to understand LLM-generated code (arXiv 2504.19037).

## 5. The gap

- Prompt Problems makes NL-to-code an exercise but leaves the translation a black box: student sees prompt in, tests out.
- CoLadder shows prompt-to-code links but for experts, hand-authored, for control rather than learning.
- Nobody has (a) used pseudocode specifically as the student's representation in an executable LLM exercise, (b) attributed generated code back to it automatically at line level, and (c) asked whether that helps novices debug and decompose.

One-line gap statement: *Existing LLM-based exercises let novices express algorithms in natural language but hide how that language becomes code; we make the translation visible and use it as feedback on the student's decomposition.*

## 6. Contribution (draft)

1. An interaction technique: pseudocode-first exercises with real-time translation and a learner-initiated attribution pass that links generated Python back to the learner's pseudocode, maps test failures to steps, and flags model-added (unmatched) statements.
2. A web prototype (side-by-side editors, real-time LLM translation, a learner-initiated attribution pass with structured source-span mappings, Pyodide execution, test suite).
3. A preliminary think-aloud evaluation with ~5 CS1-level participants comparing attribution against a tests-only (Prompt Problems style) baseline on debugging success and code comprehension.

## 7. Open questions / risks

- Is attribution from LLM self-report reliable enough? Mitigation: structured output; optional ContextCite cross-check; show confidence.
- Do students write Python-with-typos instead of pseudocode, now that they can see the Python as they type? Mitigation: instructions and examples; possibly reject lines that parse as valid Python.
- Latency and flicker: live retranslation on every pause must feel responsive and must not rewrite untouched code. Mitigation: debounce, streaming, incremental line-stable retranslation; fallback is translating on Attribute and test.
- API cost: one call per edit pause. Mitigation: retranslate only changed steps; cache by pseudocode-line hash.
- Evaluation cannot measure "algorithmic thinking" in one session. Measure: locate the step responsible for a failing test; revision count to pass; comprehension questions; perceived understanding.
- Prompt Problems overlap must be acknowledged head-on in paragraph 2 of the intro.

## 8. Attribution coverage as a goal (added after discussion)

Attribution is not just a view; it is a second correctness criterion alongside the test suite.
- Tests check **behaviour**. Attribution coverage checks **decomposition**.
- **Chunk** = Python statement at AST level (assignment, for/if/while header, return, call, etc.).
- **Orphan chunk**: generated code with no source pseudocode line. Means the LLM filled a gap the student left (missing edge case, forgotten return, unrequested conversion).
- **Dead step**: pseudocode line that produced no chunk. Means the step was redundant, ignored, or too vague to act on.
- Two coverage metrics: code-by-pseudocode and pseudocode-by-code. Both are feedback on decomposition and both are measurable in the study (orphan count across revisions).

Mode: **permissive with flagging** (recommended). Translate normally as the learner types; on Attribute and test, render orphans in amber and define "done" as all tests pass AND zero orphans. Strict mode (refuse to generate unattributed code) noted as alternative; harder to make the LLM obey and frustrating.

Rules for what counts as attributed (define before building):
- Scaffolding (function signature, imports, the final return when the task asks for a return) attributes to the task statement, never an orphan.
- Setup required by a step (e.g. `count = 0` for "count the evens") attributes to that step. Rule: a chunk is attributed if it is *necessary to implement* some step.
- One step -> many chunks is fine and shown as fan-out (signals a coarse step). Not an error.
- Orphan = generated behaviour that no learner-authored pseudocode step specifies, including logic required by the task that the learner omitted. A task requirement can explain why the model supplied a branch without making that branch attributable to the learner's algorithm.

Mockup example: the task asks for the counts of even and odd integers. The learner initializes both counters, loops over the numbers, increments only the even count, and returns both counters. The model adds `else: odd_count += 1`, which is required to count odd numbers correctly but is absent from the pseudocode. The completed code passes all five example tests; without the branch, odd-only input such as `[1, 3]` produces `(0, 0)` instead of `(0, 2)`. Highlight the branch in amber and prompt the learner to specify the missing case. The attribution display reads **6 of 7 statements linked**, **4 of 4 steps linked**, and **1 model-added branch**; the `else` keyword is part of the conditional, not a separate Python statement.

Implementation: **live translation followed by a separate attribution pass**. Translation updates Python as the learner edits pseudocode. On **Attribute and test**, the attribution pass emits structured mappings from each generated statement to its source pseudocode span or null, and the test suite checks the same code version. Parse with Python `ast`, verify every statement node has a mapping, and compute both coverages. Optional audit pass (second LLM call or ContextCite) on the mappings. Keep results tied to the checked pseudocode/code version; subsequent edits require a new check.

Contribution line: *coverage-constrained translation* -- generated code is accepted only when every semantic chunk is attributable to a pseudocode step, so gaps in the student's algorithm surface as orphan code instead of being silently filled by the LLM.
