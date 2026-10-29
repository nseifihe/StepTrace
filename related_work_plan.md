# Related work plan

Four paragraphs. Each source has a one-line summary, a note on how it serves the paragraph, and a feedback slot.
Status key: **have** = already in `latex/references.bib`; **notes** = listed in `notes.md` but not in the bib; **new** = found in this search.

---

## P1. What skills matter when AI writes the code

Claim: delegating code authoring to a model is acceptable. The learner must still own the algorithm and understand the code that results.

### 1.1 Denny et al., "Computing Education in the Era of Generative AI", CACM 2024 — have

Field-level argument that learning outcomes shift toward comprehension, evaluation, and problem solving.
Use: opening sentence on the shift.

Feedback:

### 1.2 Denny et al., "Prompt Problems", SIGCSE 2024 — have

States the shift from writing code to reading, comprehending, and evaluating generated code.
Use: second source for the shift. Also returns in P2.

Feedback:

### 1.3 Vadaparty et al., "CS1-LLM", ITiCSE 2024 — have

A CS1 course that teaches with LLMs from the start and still assesses understanding and decomposition.
Use: evidence that instructors already act on the shift.

Feedback:

### 1.4 Poitras et al., "Examining the Assistance Dilemma with LLM-Based Code Generators", VGCEC 2024 — new

Learners mainly used AI to translate subgoals into code. Weaker readers relied on it more.
Use: supports the "learner designs, model translates" framing.

Feedback:

### 1.5 Lister et al., "A multi-national study of reading and tracing skills", SIGCSE Bulletin 2004 — new

Many students cannot trace code after CS1. Tracing is a prerequisite for problem solving.
Use: pre-LLM evidence that reading code is a skill in its own right.

Feedback: Not relevant. dont include

### 1.6 Lopez et al., "Relationships between reading, tracing and writing skills", ICER 2008 — new

Hierarchy: construct knowledge, then tracing and explain-in-plain-English, then writing.
Use: comprehension sits below writing in the hierarchy, so it survives when writing is delegated.

Feedback: Not relevant remove

### 1.7 Lister et al., "Further evidence of a relationship between explaining, tracing and writing", ITiCSE 2009 — new

Replication in Python. Students who cannot trace cannot explain.
Use: optional second citation with 1.6.

Feedback: Not relevant

### 1.8 Fowler et al., "Reevaluating the relationship between explaining, tracing, and writing skills", CSE 2022 — new

Replication with 600+ students. Similar hierarchies fit; the exact order is uncertain.
Use: honest caveat on 1.6 if a reviewer knows this literature.

Feedback: not relevant

### 1.9 Xie et al., "A theory of instruction for introductory programming skills", CSE 2019 — new

Four skills: tracing, writing syntax, comprehending templates, writing with templates.
Use: argues that syntax is a separable skill, so removing it does not remove the others.

Feedback: good. Also include some argument about how people already use block based programming to delegate away syntax.

### 1.10 Wing 2006 "Computational thinking" / Futschek 2006 "Algorithmic thinking" — new, not yet located

Definitions. Use: define "algorithmic thinking" once.

Feedback: sure. but only ifi like the definition it gives. I think the definition i have in my proposl so far is good.

---

## P2. AI-powered learning tools and their drawbacks

Blank for now. Candidates to discuss later:

### 2.1 Kazemitabaar et al., "CodeAid", CHI 2024 — have

Feedback:

### 2.2 Denny et al., "Prompt Problems", SIGCSE 2024 — have

Feedback:

### 2.3 Kazemitabaar et al., "How Novices Use LLM-based Code Generators", Koli 2023 — new

Feedback:

### 2.4 Yeh et al., "Bridging Novice Programmers and LLMs with Interactivity", SIGCSE 2025 — new

Feedback:

### 2.5 Ponzini et al., "Toward the use of Generative AI to develop Computational Thinking by supporting Problem Decomposition", 2024 — new

Feedback:

### 2.6 Prompt Problems extensions (notes: arXiv 2401.10759, 2410.03063, 2412.12800, 2503.04267) — notes

Feedback:


## P2b. Existing products (added 2026-10-24)

Why this paragraph exists: the rubric scope names "industry and trade articles" and "a review of existing products". All 23 current citations are scholarly. This paragraph covers the product category.

Claim: products split the same two ways as the research tools in P2. General-purpose assistants hand back a whole program from a request. Education products withhold the solution or explain the student's own code. Agentic coding tools are the only products that show a step list next to the code, and they are built for programmers and do not check the output against the steps.

Placement: own subsection ("Existing Products") between P2 and P3, or the second half of P2. See open questions.

Budget: 150 to 200 words. Current prose is about 1180 words, so this plus the Xie sentences stays under 1500.

Citation form: ACM `@online`/`@misc` entries with `url`, `urldate`, and "Retrieved ... from" text. Products change, so every entry needs an access date.

### Group A. General-purpose assistants: whole program per request

### 2b.1 GitHub Copilot, product documentation (Copilot Chat, inline suggestions, "explain" action) — new

Returns code for a request or completes code in place. Explanation is on demand and describes code that already exists; no part of the request is tied to any statement.
Use: anchor example for Group A. VERIFY current feature names on docs.github.com before citing.

Feedback:

### 2b.2 ChatGPT and Claude chat interfaces — new

Request in, program out, in a chat transcript. Same black box as Prompt Problems, without the tests.
Use: one clause with 2b.1. Cite the product page with access date.

Feedback:

### 2b.3 Agentic coding tools: Cursor (agent/plan mode), Claude Code, GitHub Copilot agent mode — new

Each turns a request into a visible step list, then edits code step by step. This is the closest product analogue to step-to-code linking. The mapping from step to edit comes from sequencing (what changed while the step was active), not from analysis of the finished code. Built for programmers.
Use: the "nearest product" sentence; feeds the gap statement. Risk: overlaps with the programmer-tools half of P3. Keep to two sentences.

Feedback:

### Group B. Education products: withhold or explain

### 2b.4 CS50 Duck (cs50.ai) — new; scholarly backing: Liu et al., "Teaching CS50 with AI: Leveraging Generative AI in Computer Science Education", SIGCSE 2024 — new

Deployed at scale. Withholds full solutions, explains error messages and the student's own code. Same stance as CodeAid and CodeHelp in P2.
Use: product that mirrors P2 Group A; lets the paragraph tie back to P2 with one sentence. Cite the SIGCSE paper, not only the site.

Feedback:

### 2b.5 Khanmigo (Khan Academy) coding help — new

Socratic tutor; withholds answers by design. Trade or documentation source.
Use: second Group B example, one clause with 2b.4.

Feedback:

### 2b.6 Codecademy AI Learning Assistant, ChatGPT Study Mode (2025) — new, optional

Hints and explanations inside a course or chat. Same stance as 2b.4 and 2b.5.
Use: optional third item; drop if the paragraph runs long.

Feedback:

### 2b.7 Replit Agent — new, optional

Builds a whole application from a natural-language description; marketed to people who do not program. The extreme of the delegation stance, with no comprehension check at all.
Use: optional one clause in Group A to mark the far end of the spectrum.

Feedback:

### Synthesis sentence (draft direction)

Products reproduce the P2 split: Group A returns the program and leaves comprehension to the user; Group B keeps the user writing the code. The agentic step list is the one product feature that puts request structure beside code, and it is for programmers and records sequence, not correspondence. No product reports which statements the request accounts for.

Feedback:

### Open questions

- Own subsection between P2 and P3, or fold into P2 as its second half?

- Include the agentic tools (2b.3)? They give the strongest "nearest product" sentence but add programmer-tool content that P3 already covers.

- CS50 Duck has a SIGCSE paper. Keep it here as a product, or move it to P2 Group A as a research tool?

- How many web citations are acceptable in CHI format? Suggest at most four, each with an access date.

---

## P3. Linking natural language to generated code

Two halves: (a) systems that link NL to code, (b) evidence that novices do not understand generated code.

### 3a. Linking methods

### 3.1 Yen et al., "CoLadder", UIST 2024 — have

Hierarchical prompt blocks, each linked to a code segment by construction. Experienced programmers.
Use: closest system. Position: links are authored, not analysed; no flag for unrequested code.

Feedback:

### 3.2 Zhang et al., "NeuroSync", UIST 2025 — have

Exposes and lets the user edit the model's understanding of intent.
Use: another way to surface the NL-to-code mapping.

Feedback:

### 3.3 "Sketch Then Generate", arXiv 2405.03998 — notes

Language-oriented code sketches with incremental feedback. Productivity-oriented.
Use: optional.

Feedback:

### 3.4 Fakhoury et al., "TiCoder: Test-Driven Interactive Code Generation", TSE 2024 — new

Clarifies intent through tests before generating.
Use: opposite strategy, clarify before vs. flag after.

Feedback: maybe its okay to include something like "grill me" .md or soemthign in this area about clarifying intent before the AI takes off.

### 3.5 Tang et al., "Direct Instruction and Summary-Mediated Prompting", VL/HCC 2025 — new

Editing code summaries to drive modification. Authors call for reliable summary-to-code traceability.
Use: supports the need for traceability.

Feedback:

### 3.6 ContextCite, arXiv 2409.00729 — notes

General span-level attribution of output to input.
Use: one sentence on attribution methods; defer to future work.

Feedback: Not relevant

### 3b. Novices and generated code

### 3.7 Zi et al., "Beginners Struggle to Understand LLM-Generated Code", FSE 2025 — have

32 CS1 students, 32.5% per-task comprehension success.
Use: core evidence.

Feedback:

### 3.8 Nguyen et al., "How Beginning Programmers and Code LLMs (Mis)read Each Other", CHI 2024 — new

120 beginners struggle to write and edit prompts and to evaluate generated code.
Use: large-sample evidence on both prompting and evaluation.

Feedback:

### 3.9 Kazemitabaar et al., "How Novices Use LLM-based Code Generators", Koli 2023 — new

Single-prompt use correlates negatively with post-test scores. Step-by-step and hybrid use correlate positively.
Use: evidence that decomposing before generating helps learning.

Feedback:

### 3.10 Vaithilingam et al., "Expectation vs. Experience", CHI EA 2022 — new

Even experienced users struggle to understand, edit, and debug Copilot output.
Use: optional; shows the problem is not only novices.

Feedback: not relevant.

### 3.11 Prather et al., "The Widening Gap", ICER 2024 — have

Struggling students adopt generated code without understanding their own solution.
Use: already in intro; reuse briefly here or drop to avoid repetition.

Feedback: I think its good to include it. Also something liek this is in my seminar presetnation of this same idea (look there to see what other issues and directions I wanted to pursue)

---

## P4. Generated code does more than asked

### 4.1 Tambon et al., "Bugs in LLM generated code", ESE 2025 — have

"Non-prompted consideration" bug category.
Use: name the phenomenon.

Feedback:

### 4.2 "DevIntent", arXiv 2608.07614 — have

Measures how often generated code violates developer intent.
Use: quantify the phenomenon.

Feedback:

### 4.3 Turpin et al., NeurIPS 2023 and Matton et al., ICLR 2025 — have

LLM self-explanations are not always faithful.
Use: caveat on self-reported attribution; may belong in Implementation instead.

Feedback:

### 4.4 Yen et al., CoLadder motivation — have

States misalignment between programmer goals and generated code as the problem.
Use: link P3 and P4.

Feedback:

---

## Open questions for discussion

- Should P1 define "algorithmic thinking" formally, or leave it informal?

- make the definition of it formal

- Should the hierarchy papers (1.5 to 1.8) be one sentence or three? the hierarhcy papers

- i dont udnerstand the purpose of the hierarchy paper

- Does P4 stay a separate paragraph or merge into the end of P3?

Feedback: p4 is seperate
