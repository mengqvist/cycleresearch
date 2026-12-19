# Research workflow versions

**For new investigations, start with `current/`.** It holds the actively maintained workflow, v0.4. The numbered folders preserve earlier versions for projects that use them. When a new version replaces it, `current/` is copied to a numbered folder first. [Current setup guide](current/README.md)

Every version ships instructions for both agents: `CLAUDE.md` for Claude Code and `AGENTS.md` for Codex. The two files hold the same protocol.

## v0.4 (current) — Computed state for hypotheses, evidence and knowledge

Each node records the agent's judgement — open, done, assumed, blocked or retired — and which revisions of its premises and which evidence files its result was checked against. Whether a node is ready, waiting, needs review or is resolved is computed from those records whenever it is needed, so it cannot drift out of step, and a review that finds a result still stands releases everything built on it at once. What the work establishes is recorded as findings: short nodes grouped by topic, each resting on the results that support it, which `node known` lists and the synthesis answers to. `node search` ranks passages by keyword across nodes, findings, the log, evidence and any source folders the owner lists. A working hypothesis can be recorded as an assumption, and everything resting on it is shown as conditional on it. A result can be disputed, and disagreements that cannot be settled yet are recorded as conflicts, which mark the results they touch as contested until they are resolved. As in v0.3, the `node` tool writes every node file and several agents can work at once. [Project setup](current/README.md) · [Claude instructions](current/CLAUDE.md) · [Codex instructions](current/AGENTS.md) · [Tool guide](current/reasoning/tools/README.md) · [Design and references](../docs/proposal-computed-state.md)

## v0.3 — Node-based research with a generated map

This workflow kept status, revisions, and dependencies in each node's header. After each cycle, the tools use those headers to update the map and dependency graph and flag inconsistencies. The agent records a structural review every ten cycles.

Agents write prose and the `node` tool writes every node file. Every cycle goes through it: the agent claims a node so no other agent takes the same one, and finishing it records the result, its effect on dependent findings, and the cycle count in one step. A parent can be resolved only once it declares each of its children's results as a premise, so a later change to a child flags the parent for review. A node file edited any other way is caught and has to be restored. Several agents can therefore work on one investigation at once, as sessions running side by side or as subagents sent out by one session, without being told about each other. [Project setup](v0.3/README.md) · [Claude instructions](v0.3/CLAUDE.md) · [Codex instructions](v0.3/AGENTS.md)

## v0.2 — Long Division for Thinking

The first node-based version supported a long investigation across short agent sessions. The researcher wrote `reasoning/question.md` with the baseline, a way to check the answer, and a cycle budget. The agent broke the question into smaller questions and tests, each with its own file under `reasoning/nodes/`.

Each node recorded its evidence, what could overturn its finding, and the next action so another session could resume the work. Parent nodes combined the findings, and revision links showed which conclusions to revisit when evidence changed. `map.md` tracked the provisional answer and work queue, while `log.md` kept a short entry per cycle. [Project setup and question template](v0.2/README.md) · [Claude instructions](v0.2/CLAUDE.md) · [Codex instructions](v0.2/AGENTS.md)

## v0.1 — Research diary

The first version used `diary.md` to track an investigation. At the top, the agent marked each hypothesis as active, confirmed, or killed. After each step, it appended a short entry covering what it did, what it found, what the result implied, and what to try next.

Each step had its own numbered folder under `steps/`. Experiments kept `run.py` alongside its output in `results.txt`. Reasoning steps used `reasoning.md` to record the argument and what would falsify its conclusion. [Project setup](v0.1/README.md) · [Claude instructions](v0.1/CLAUDE.md) · [Codex instructions](v0.1/AGENTS.md) · [Diary template](v0.1/diary.md)
