# Research workflow versions

**For new investigations, start with `current/`.** It holds the actively maintained workflow. The numbered folders preserve earlier versions for projects that use them. [Current setup guide](current/README.md)

## v0.3 (current) — Node-based research with a generated map

The current workflow keeps status, revisions, and dependencies in each node's header. After each cycle, `tree.py` uses those headers to update the map and dependency graph and flag inconsistencies. The agent records a structural review every ten cycles. [Project setup](current/README.md) · [Claude instructions](current/CLAUDE.md)

## v0.2 — Long Division for Thinking

The first node-based version supported a long investigation across short agent sessions. The researcher wrote `reasoning/question.md` with the baseline, a way to check the answer, and a cycle budget. The agent broke the question into smaller questions and tests, each with its own file under `reasoning/nodes/`.

Each node recorded its evidence, what could overturn its finding, and the next action so another session could resume the work. Parent nodes combined the findings, and revision links showed which conclusions to revisit when evidence changed. `map.md` tracked the provisional answer and work queue, while `log.md` kept a short entry per cycle. [Project setup and question template](v0.2/README.md) · [Claude instructions](v0.2/CLAUDE.md)

## v0.1 — Research diary

The first version used `diary.md` to track an investigation. At the top, the agent marked each hypothesis as active, confirmed, or killed. After each step, it appended a short entry covering what it did, what it found, what the result implied, and what to try next.

Each step had its own numbered folder under `steps/`. Experiments kept `run.py` alongside its output in `results.txt`. Reasoning steps used `reasoning.md` to record the argument and what would falsify its conclusion. [Project setup](v0.1/README.md) · [Claude instructions](v0.1/CLAUDE.md) · [Diary template](v0.1/diary.md)