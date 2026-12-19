# v0.4 — Long Division for Thinking

In long division, the work on the page tells you where to pick up the calculation. This workflow does the same for an investigation that spans several sessions. You define the question and what evidence would settle it. The agent breaks it into smaller questions and gives each one a file, called a node. An agent starting a fresh session can open a node, see why the question matters, check the evidence it cites, and carry out the next operation.

## Set up the target repository

The starter is this folder, `versions/current/` in cycleresearch. It includes the agent instructions, tools, command reference, and regression tests.

```text
README.md                 # Setup and first-run guide
AGENTS.md                 # Instructions for Codex
CLAUDE.md                 # Instructions for Claude Code
reasoning/
├── question.md           # Supplied empty for your question
├── map.md                # Starting map, including the budget line
├── .gitignore            # Keeps the search index out of version control
└── tools/
    ├── tree.py           # Computes each node's state and standing; validates nodes; generates the map and graph
    ├── node              # The only writer of node files: new, claim, finish, set, synthesize, show, related, known, search, …
    ├── search.py         # Keyword search over nodes, findings, notes, the log, evidence and sources
    ├── handoff_store.py  # Crash-safe file updates and recovery for node
    ├── README.md         # Command reference and handoff examples
    └── tests/            # Tool regression tests
```

If you work directly in a fresh copy of the starter, open `reasoning/question.md` and write your question using the outline below. To add the framework to another repository, copy the whole starter `reasoning/` folder, preserving the executable bit on `tools/node`. Place `AGENTS.md` at the repository root for Codex, `CLAUDE.md` for Claude Code, or both. If the target already has agent instructions, merge the protocol into them.

On the first run, the agent fills in the map and creates the first node under `reasoning/nodes/`. The log starts with the first finished cycle. It creates `reasoning/evidence/` when it saves evidence. To resume an existing investigation, use its existing `reasoning/` folder and the resume prompt below.

The bundled tests are available for optional verification. [Tool guide](reasoning/tools/README.md)

## Write the research question

Describe the observation that prompted the investigation and point to evidence the agent can inspect. For example, “Why does the parser skip records only when the input is split across chunks?” suggests a first test: feed the same input to the parser whole and in chunks, then compare both outputs against a known-good record list.

Use this outline for `reasoning/question.md`. Replace the prompts with details from your project.

```markdown
# Research question

## Question and scope
What did you observe? What do you want explained or solved?
Which cases, definitions, and constraints matter?

## Baseline and evidence
What happens now, and how can someone reproduce it?
Name the command, input files, and reference or measurement you trust.
Identify assumptions that still need testing.

## Success condition
What result would answer the question? How will you check it?
Describe what you could still conclude if the evidence is inconclusive.

## Optional first test
If you already have a first test in mind, describe it and the output you’d expect. Otherwise, let the agent choose one.
```

In the parser example, a useful first task would save a failing input and identify the first missing record. A possible success condition would require an explanation of why that record disappears and a regression test covering the failing chunk boundary. That gives the first node a concrete job while leaving the cause open.

The budget is not part of the question. The agent instructions set it to 500 cycles, with a structural review every ten. To change it, edit the number in section 3 of both `CLAUDE.md` and `AGENTS.md`, and the second number in the **Budget** line of `reasoning/map.md`.

## Start or resume a run

Start your agent in the target repository root. For a fresh investigation, give it this prompt:

> Read the project instructions and `reasoning/question.md`. Fill in the map's current picture, create the first executable node, then carry out its next operation. Continue under the workflow’s stopping rules.

For a later session:

> Read the project instructions, `reasoning/question.md`, and `reasoning/map.md`. Resolve any pending updates that affect the work, select a ready node, and resume from its next operation.

## Run one agent or several

Agents write prose; the `reasoning/tools/node` commands write every node file and keep the tree consistent. That holds whether an agent works alone, beside other sessions, or as a subagent. Each node records the agent's judgement — open, done, assumed, blocked or retired — and which versions of the results and evidence files its own result was checked against. Whether a node is ready, waiting, needs review or is resolved is computed from those records whenever it is needed, so it never goes stale. `new` creates a node, including a conflict that disputes one result or records that several disagree, and a finding that states what settled results have established; `claim` reserves a node so no other agent takes it; `finish` records the result or a review, logs the cycle with the state changes it caused, and updates the map; `support` adds results to a finding's support; `set` blocks, retires or moves a node; and `synthesize` writes the answer. `show`, `related`, `known` and `search` are read-only: the context for a node with its state and standing, its neighbours up and down the tree, the findings by topic, and a ranked keyword search across everything the investigation has written. The tool also notices a node file edited any other way and refuses further changes until `restore` undoes the edit, keeping the edited text for reuse. Because every agent claims its nodes, you can start another session at any time without telling the ones already running.

Start every session from the same folder on one machine. Keep the whole investigation there, including the hidden `reasoning/.handoff/` folder, and not on a network drive or in a synced folder. [Tool guide](reasoning/tools/README.md#working-on-a-node-across-sessions)

## Follow the investigation

| To find out… | Open |
|---|---|
| What is the provisional answer, and what happens next? | `reasoning/map.md`. The agent writes the current picture and priorities. The tools generate the tree, the work queue with titles, and the unresolved conflicts. |
| Where was something found or discussed? | `reasoning/tools/node search WORDS` ranks passages across nodes, findings, the log, the map and evidence. To include sources kept outside `reasoning/`, such as the text layers of papers, list their folders in `reasoning/search-paths.txt`, one per line relative to the repository root. |
| What has the investigation established? | `reasoning/tools/node known` lists the findings by topic, each with the results that support it and its standing; `--full` adds their Results. |
| What supports a finding? | Its file in `reasoning/nodes/`, such as `N001.md`, and the results in its `Depends on`. The result records the evidence, limitations, and what could overturn it. Scripts, inputs, and outputs go in `reasoning/evidence/`; a finding whose linked evidence changes shows as needing review. |
| How far can a finding be relied on? | Its standing, shown by `reasoning/tools/node show N001` and in the map: established, conditional on named assumptions, contested by an unresolved conflict, or provisional. `node related N001 --foundations` lists everything it rests on. |
| What changed over time? | `reasoning/log.md` for a short entry per cycle and `reasoning/reviews.md` for decisions made at structural reviews. |
| Which conclusions depend on a result? | `reasoning/graph.md`. Solid arrows connect parents to children. Dashed arrows connect a premise to the node that used it, labeled with the revision checked; rounded boxes are findings, and dotted arrows link conflicts to what they dispute. |

Once the first node exists, run the following command from the target repository root to validate the nodes, refresh the tree and queue in the map, and write the graph. The node commands run this update whenever they change a node, so agents never need to; run it yourself to check an investigation. Add `--check` for a read-only validation.

```bash
uv run python reasoning/tools/tree.py
```

The script uses the Python standard library. With Python 3.10 or later installed, you can also run `python3 reasoning/tools/tree.py` directly.

Every ten cycles, or sooner if a premise fails or progress stalls, the agent reviews whether the work is moving the answer forward. Decisions that need your input appear under **Owner decisions** in the map. The agent can continue independent work while those decisions are open.

When the question is answered, the budget runs out, or all useful work is blocked, the agent responsible for the overall answer writes `reasoning/synthesis.md` with `node synthesize`. Read it for the answer, its supporting findings and nodes, the assumptions and conflicts it depends on, and what remains open. The first line of the map's tree says whether the synthesis is still current and what its standing is. At an ordinary session pause, the map and the next operation in the selected node are the handoff.
