# v0.1 project setup

In v0.1, you describe the research question in `problem.md`. The agent keeps its hypotheses and step log in `diary.md`, with scripts, results, and written arguments under `steps/`.

## Prepare a working copy

Start in the root of a fresh clone or worktree of the project you want the agent to investigate. Copy these files from the v0.1 folder into that root, keeping their names. When resuming an investigation, keep the project's filled-in problem and diary.

| File | Purpose |
|---|---|
| [problem.md](problem.md) | The problem statement you fill in before starting. |
| [diary.md](diary.md) | The starting diary, including the step budget. |
| [CLAUDE.md](CLAUDE.md) or [AGENTS.md](AGENTS.md) | The v0.1 instructions for Claude Code or Codex, respectively. Copy both if you use both agents. |

For Python experiments, list the project dependencies in `pyproject.toml`. If you need a starting file, use the [repository's pyproject.toml](../../pyproject.toml). Run `uv sync` in the working copy to install the dependencies.

## Fill in `problem.md`

| Template section | What to write |
|---|---|
| Problem | State the question precisely. Define the inputs and what the agent should determine. |
| Context | Explain where the question comes from and why the answer matters. |
| Known Facts | Record established results, baseline measurements, or examples the agent can rely on. |
| Desired Output | Specify the deliverable and how to judge success. For example, ask for a program that passes named test cases or a proof that covers all inputs under stated assumptions. |
| Constraints / Preferences | List limits such as runtime or memory, along with preferred languages or permitted libraries. |
| Literature (optional) | Give paths to relevant papers or references. |
| Codebase Hooks (optional) | Point to the files, functions, datasets, or tests the agent should start from. |

## Start or resume the investigation

Set the step budget in the comment at the top of `diary.md` if desired. The template starts with `<!-- BUDGET: 30 -->`. Leave the **Hypotheses** and **Session Log** sections for the agent to maintain. Launch Claude Code or Codex in the working copy. [Launcher instructions](../../README.md#three-ways-to-run)

On a fresh run, the agent reads the problem and diary, restates the question, and records its first hypothesis. Each experiment gets a numbered folder under `steps/` containing `run.py` and its output in `results.txt`. Each reasoning step gets a folder with a `reasoning.md` covering the question, argument, conclusion, and what would falsify it.

After each step, the agent updates the hypotheses at the top of the diary and appends what it did, found, inferred, and plans to try next. A later session resumes from those entries. The final diary entry summarizes the conclusion or, if the budget runs out, what to try next.
