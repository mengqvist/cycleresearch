# v0.3 — Long Division for Thinking

In long division, the work on the page tells you where to pick up the calculation. This workflow does the same for an investigation that spans several sessions. You define the question and what evidence would settle it. The agent breaks it into smaller questions and gives each one a file, called a node. An agent starting a fresh session can open a node, see why the question matters, check the evidence it cites, and carry out the next operation.

## Set up the target repository

Use the main README for Docker setup, login, and launch commands. For v0.3, copy the agent instructions and `tree.py` from this folder, and put your research question in `reasoning/question.md`. [Docker setup](../../README.md#docker-setup) · [Runner files](../../README.md#1-copy-the-runner-files) · [Login and launch](../../README.md#3-launch-from-the-target-repository)

| File from this folder | Where it goes in the target repository |
|---|---|
| [CLAUDE.md](CLAUDE.md) for Claude Code or [AGENTS.md](AGENTS.md) for Codex | At the repository root, keeping the filename. Copy both if you use both agents. |
| [tree.py](tree.py) | `reasoning/tools/tree.py`. Its location lets it find the nodes and map. |

From the target repository root, create the directories with `mkdir -p reasoning/nodes reasoning/evidence reasoning/tools`. Copy the files, then write `reasoning/question.md`. The agent creates the map, log, and first node when you start.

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

## Budget and optional first test
Budget: 500 cycles. Review the investigation every 10 cycles.
If you already have a first test in mind, describe it and the output you’d expect. Otherwise, let the agent choose one.
```

In the parser example, a useful first task would save a failing input and identify the first missing record. A possible success condition would require an explanation of why that record disappears and a regression test covering the failing chunk boundary. That gives the first node a concrete job while leaving the cause open.

## Start or resume a run

Launch the agent from the target repository using the shell script you copied. For a fresh investigation, give it this prompt:

> Read the project instructions and `reasoning/question.md`. Create the initial map and the first node, then carry out its next operation. Continue under the workflow’s stopping rules.

For a later session:

> Read the project instructions, `reasoning/question.md`, and `reasoning/map.md`. Resolve any pending updates that affect the work, select a ready node, and resume from its next operation.

## Follow the investigation

| To find out… | Open |
|---|---|
| What is the provisional answer, and what happens next? | `reasoning/map.md`. The agent writes the current picture and priorities. The script generates the tree and lists nodes by status. |
| What supports a finding? | Its file in `reasoning/nodes/`, such as `N001.md`. The result records the evidence, limitations, and what could overturn it. Scripts, inputs, and outputs go in `reasoning/evidence/`. |
| What changed over time? | `reasoning/log.md` for a short entry per cycle and `reasoning/reviews.md` for decisions made at structural reviews. |
| Which conclusions depend on a result? | `reasoning/graph.md`. Solid arrows connect parents to children. Dashed arrows connect a premise to the node that used it, labeled with the revision used. |

After recording each cycle, the agent runs the following command from the target repository root. It reads the node headers, regenerates the tree and queue in the map, writes the graph, and reports inconsistencies. It needs at least one node. Add `--check` to check the nodes without writing files.

```bash
uv run python reasoning/tools/tree.py
```

Every ten cycles, or sooner if a premise fails or progress stalls, the agent reviews whether the work is moving the answer forward. Decisions that need your input appear under **Owner decisions** in the map. The agent can continue independent work while those decisions are open.

When the question is answered, the budget runs out, or all remaining tasks are blocked, read `reasoning/synthesis.md` for the answer, the node revisions that support it, its limitations, and the most valuable remaining question.
