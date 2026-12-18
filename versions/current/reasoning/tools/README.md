# Node structure and handoff checks

`node` is the only writer of node files: agents write prose in drafts, and the tool writes titles and headers, validates the whole tree with `tree.py`, and updates the map, graph and log. `tree.py` can also be run on its own to check an investigation.

`tree.py` checks the record an agent leaves behind. It does not judge research quality, confidence, or the method the agent chooses. It never edits a node, changes its status, or updates a revision pin automatically.

```sh
uv run python reasoning/tools/tree.py          # validate and regenerate map/graph
uv run python reasoning/tools/tree.py --check  # validate without writing
uv run python -m unittest discover -s reasoning/tools/tests -v
```

Errors exit with code 1 and leave generated files unchanged. Fix the reported errors and rerun; the existing generated map may describe the previous state. Warnings exit with code 0 and appear in the generated map. `--root PATH` selects a different investigation; `--cycle N` overrides the cycle used for lease checks.

Every node needs a matching filename/title, exactly one Status, Revision, Parent, and Depends on header, and a nonempty Task and local context section. Cycles is optional; Lease is required only for IN_FLIGHT. Unknown or duplicate header fields, duplicate dependency entries, impossible revisions, broken references, and parent/dependency cycles are errors.

| State or condition | Check |
|---|---|
| Unfinished node | Done when, Next operation, and Required context must contain text; an explicit `None.` is sufficient for context |
| Unfinished result | May be absent, empty, or provisional |
| RESOLVED node | Must contain a Result beyond empty scaffolding; an inconclusive or negative finding is valid |
| READY node with old pins or premises under review | Warning, including transitive paths; the next operation may investigate or repair them |
| RESOLVED node with old pins or premises under review | Error; reconcile the premise or mark the consumer NEEDS_REVIEW |
| NEEDS_REVIEW or IN_FLIGHT with old pins | Warning; preserve the snapshot until review or the dispatched operation returns |
| Unfinished or retired premise | Warning for READY/RESOLVED consumers; status alone does not invalidate an explicitly recorded provisional finding |
| Unpinned dependency or expired lease | Warning; requires agent judgment/reconciliation |

Sections accept free-form prose and additional headings. The checker does not require fixed Result subfields, word counts, confidence scores, or a particular experimental method. Core section headings must be unambiguous; headings inside fenced examples are ignored. Recognizing an obvious placeholder is not a test of whether a result is true or sufficiently supported.

The READY list still reports workflow status, not permission to rely on every premise. Read its annotations. Explicit review work remains possible even when dependencies are unsettled.

Initialization reuses an existing Tree heading. Ambiguous or incomplete generated markers are errors, so regeneration cannot silently overwrite unrelated manual content. `tree.py` on its own does not implement multi-file transactions, locking, or interruption recovery; the `node` commands below add them.

## Working on a node across sessions

Run these commands from the repository root. The owner names the agent and session, such as `claude-k3q9vz` or `codex-e7f02b`. The claim prints a token on stdout. Each session keeps its own draft file.

```sh
tool=./reasoning/tools/node
"$tool" show N014
token=$("$tool" claim N014 --owner claude-k3q9vz)
cp reasoning/nodes/N014.md /tmp/N014-claude-k3q9vz.md
# Edit the body of the draft. Declare a changed premise with --depends.
"$tool" finish N014 --claim "$token" --draft /tmp/N014-claude-k3q9vz.md \
    --summary "The second observation rules out the proposed ordering."
```

To create a node, write its body — the sections from `## Task and local context` down — and give the tool the rest:

```sh
"$tool" new --parent N013 --title 'Does the order of fragments matter?' \
    --depends 'N012@2' --draft /tmp/new-node.md    # prints the new ID, for example N020
```

The tool writes the title line and header, checks the new node with the rest of the tree, and refuses it if anything is wrong, such as a missing section, an unknown parent or a pin that is not the premise's current revision. Each ID is issued once: it skips IDs of existing nodes, archived revisions and earlier issues, so sessions creating nodes at the same time never get the same one. `--status WAITING` or `BLOCKED` creates a node that is not yet ready.

To change an unclaimed node's status or parent, give the reason, which the tool records in the node:

```sh
"$tool" set N017 --status NEEDS_REVIEW --reason 'The question now excludes cached files.'
"$tool" set N009 --status RETIRED --reason 'Superseded by N015. Revive if level 9 matters again.'
"$tool" set N011 --parent N015 --reason 'Same sub-question as N015.'
```

Statuses that `set` accepts are READY, WAITING, BLOCKED, NEEDS_REVIEW and RETIRED. A finished node can only be flagged NEEDS_REVIEW or RETIRED; to rework it, claim it with `--reopen`. A NEEDS_REVIEW flag is carried to every node that depends on the flagged one, as after a material finish. `set` refuses claimed nodes and parent loops, and spends no cycle.

To move around the tree without opening files, `"$tool" related N014` lists the node's parent, children, premises (with a note if a pin is stale) and consumers.

`node --root PATH show N014` selects another investigation. The packet includes the question, map, node and local Markdown links listed in Required context. A link such as `[Finding](N003.md#result)` expands to the pinned Result. For a stale pin the command looks up the archived revision and tells you if that historical text is unavailable. Small text files (up to 16 KiB) are included. Large inputs, external locations and other anchors remain references.

A new claim accepts READY or NEEDS_REVIEW. Use `--reopen` for an intentional new cycle on a node in any other status, such as a finished, waiting or blocked task. To take over an abandoned claim, read the owner, time and generation with `show`, then use `claim N014 --owner codex-e7f02b --reclaim GENERATION`. This fences out the old token even if that session returns. A hand-written IN_FLIGHT lease, as older versions of the protocol used, must be settled before the node can be claimed.

With `--draft FILE`, finish accepts a full Markdown node or prose to replace just its Result. Use `--status BLOCKED` with a draft recording the blocker and resumption condition, or `--status READY` with the next operation. The default outcome is RESOLVED. For a claimed node, the tool owns the status, revision, cycles and lease fields. A full draft must match the claimed node's ID, parent and base revision. An existing node edited outside the tool since claim produces a conflict. Preserve the manual edit, review the current node and merge it into a separate draft before reclaiming.

A draft finish advances the revision when the Result or dependency list changes. Use `--editorial` for wording-only edits, or `--material` when assumptions or evidence change despite identical Result text. A material finish archives the prior node in `.handoff/history/`, flags dependent findings for review and records changes against outstanding claims. For a draft, `--depends` can replace the full dependency list, including with `none`.

When the same premises have newer revisions, compare them with the argument. If the finding, assumptions, and evidential basis still hold, finish the review with the complete list of checked pins and a reason:

```sh
"$tool" finish N014 --claim "$token" --depends 'N003@2, N009@1' \
    --repin 'The corrected range describes a different cohort. The counts used here are unchanged.'
```

This records the old and new pins and the reason in the node, logs one review cycle, and keeps the result revision. Existing downstream review flags still require reconciliation. Adding or dropping a premise, editing the Result, or changing the evidence calls for a draft finish. Both forms check the submitted pins. If a premise changed during your claim, inspect the change and also pass `--reconciled` to acknowledge it.

A successful finish adds one cycle in completion order, updates the budget and log, and regenerates the tree and graph. Agents still author the interpretation, parent integration notes, manual map sections, structural reviews and synthesis. Revisit those summaries when a premise changes. Retrying the same accepted submission returns its receipt without logging a second cycle. Keep the draft until you have that receipt.

Keep the complete investigation, including `.handoff/`, on one shared local POSIX filesystem. All participating writers must use the commands for managed node, log, budget and graph updates. Coordinate direct human edits separately. Both CLI entry points share a short directory lock. Each node command first completes a pending file journal, so a fresh session can run `show` after an interruption. If a human edit conflicts with recovery, the tool identifies the file and retains the journal. Back up the investigation as a unit, including the hidden directory.
