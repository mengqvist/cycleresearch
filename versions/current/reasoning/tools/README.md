# Node tool and computed state

`node` is the only writer of node files. Agents write prose in drafts, and the tool writes the titles and headers, checks the whole tree, and updates the map, graph and log. `tree.py` computes every node's state and standing, lints the records, and renders the map's Tree block. It can also be run on its own to check an investigation.

```sh
uv run python reasoning/tools/tree.py          # validate and regenerate map/graph
uv run python reasoning/tools/tree.py --check  # validate without writing
uv run python -m unittest discover -s reasoning/tools/tests -v
```

Errors exit with code 1 and leave generated files unchanged. Warnings exit with code 0 and appear in the map. `--root PATH` selects another investigation, for `tree.py` and for every `node` command. The design and the reasons for it are in `docs/proposal-computed-state.md` in cycleresearch.

## What is stored and what is computed

A node's header records judgements and what they rest on. Nothing in it describes the node's current state, because that depends on other nodes and would go stale:

| Field | Meaning |
|---|---|
| `Outcome` | `OPEN`, `DONE`, `ASSUMED`, `BLOCKED` or `RETIRED`: the agent's judgement, set through `finish`, `set` or `new` |
| `Revision` | The version of the result. 0 means no result yet, and the first result is revision 1 |
| `Parent`, `Depends on` | The node's place in the tree, and the results it uses, as bare IDs. A finding has no `Parent`; its `Depends on` is its support |
| `Kind`, `Topic` | Only on a finding: `Kind: finding` and the topic it is grouped under |
| `Conflicts` | Only on a conflict: the result or results it disputes |
| `Found wrong` | On a conflict finished `DONE`: the disputed results it found wrong, or `none` |
| `Checked` | The revisions of the premises and examined results the agent had in front of it at the last finish, such as `N002@1, N005@2` |
| `Evidence` | Files under `evidence/` linked from the node's body, each with a content hash taken at the last finish |
| `Cycles` | The cycles in which the node was finished |

A node's **premises** are its `Depends on` list plus its children, except retired ones and conflicts: a parent's result integrates its children. A **finding** is a node with no parent that states one piece of knowledge; its premises are the results supporting it, and it is computed like any other result. A result is **settled** when its outcome is `DONE` or `ASSUMED` and its state is RESOLVED. A claim never changes whether a result is settled.

**Workflow state** is computed for each node, in order, from the records:

| Outcome | State | When |
|---|---|---|
| any | IN_FLIGHT | A claim is live. Shown on the node only; consumers react to how the work ends |
| `OPEN` | WAITING | Something in `Depends on` has no result yet, or is a finished result that is not settled |
| `OPEN` | READY | Otherwise. A premise with a provisional result, and children not yet settled, are noted, not waited on |
| `DONE`, `ASSUMED` | WAITING | A premise is not settled, or a conflict that would find this revision wrong is not settled |
| `DONE`, `ASSUMED` | NEEDS_REVIEW | This revision is defeated; or a premise has moved since it was checked, is not yet checked, or has been retired or dropped; or an evidence file has changed or gone |
| `DONE`, `ASSUMED` | RESOLVED | Everything checked is current |
| `BLOCKED`, `RETIRED` | BLOCKED, RETIRED | As recorded |

WAITING comes before NEEDS_REVIEW: a node is reviewed once, after what it rests on has settled, and never against a mixture of old and new premises.

A conflict **finds a revision wrong** when it is finished `DONE` with that result in `Found wrong`, examined exactly that revision, and is itself settled. The result then needs review, and a review cannot overrule the verdict. If the conflict has such a verdict but is not settled, the result waits instead. Revising the result answers the conflict, since the verdict applies only to the revision examined.

**Standing** is computed for every result:
- *conditional on* the `ASSUMED` nodes among it and everything it rests on;
- *contested by* unresolved (`OPEN` or `BLOCKED`) conflicts over it or anything it rests on, including a conflict that disputes a single result;
- *provisional* while it or anything it rests on is not settled;
- *established* otherwise.

It does not affect the workflow. Settled conflicts that examined the current revision and did not find it wrong are listed as *withstood*.

## Commands

Run these from the repository root. An owner names the agent and session, such as `claude-k3q9vz` or `codex-e7f02b`.

```sh
tool=./reasoning/tools/node
"$tool" show N014                                   # context packet, with state and standing
token=$("$tool" claim N014 --owner claude-k3q9vz)   # prints the claim token
sed -n '/^## /,$p' reasoning/nodes/N014.md > /tmp/N014-claude-k3q9vz.md   # the body, as a draft
"$tool" finish N014 --claim "$token" --draft /tmp/N014-claude-k3q9vz.md \
    --summary "The second observation rules out the proposed ordering."
```

### new

```sh
"$tool" new --parent N013 --title 'Does the order of fragments matter?' \
    --depends N012 --draft /tmp/new-node.md        # prints the new ID, such as N020
```

The draft is the node's body, from `## Task and local context` down, and the tool writes the title line and header. A body with a Result starts at revision 1, as a provisional result, and otherwise at revision 0. `--outcome BLOCKED` creates a node waiting on an outside input. `--claim OWNER` creates and claims the node in one locked step, printing the ID and the token on one line: `read -r id token < <("$tool" new ... --claim claude-k3q9vz)`.

`--conflicts N007` makes the node a dispute of N007's result, such as an audit or a counterexample; `--conflicts 'N003, N005'` records that those results disagree. A conflict that cannot be settled yet is created with `--outcome BLOCKED` and the condition that would settle it in the body. Each ID is issued once, even when sessions create nodes at the same time.

`new` refuses a missing section, an unknown or retired node, and any link that would make a result rest on itself, directly or through a conflict. Putting an ordinary child under a finished node is allowed, but the parent's result must then integrate it. The tool says so: the parent waits until the child settles, then needs review. Work that only checks or extends a finished result goes beside it, with that result in `--depends`, or disputes it with `--conflicts`.

### Findings: new --finding, support, known

```sh
"$tool" new --finding --topic 'Long helices' --title 'The model under-predicts helices longer than 30 residues' \
    --depends 'N244, N665' --draft /tmp/finding.md      # the draft starts at "## Result"
"$tool" support N412 --by N702 --note 'A third lab shows the same deficit.'
"$tool" known                    # every finding by topic, with what it rests on
"$tool" known long helices       # findings whose topic or statement contains these words
"$tool" known N244 --full        # findings resting on N244, with their Results
```

A finding is created `DONE`, or `ASSUMED` for a working hypothesis, at revision 1, on settled results only; it records their revisions in `Checked` and hashes any evidence it links, like a finish. It has a topic and no parent, so it sits outside the work tree; naming a new topic prints the existing ones, and a topic that differs only in case keeps the first spelling. It is claimed, reviewed, revised and retired like any node, but is never `OPEN` or `BLOCKED`.

`support` adds settled results to a finding's support without changing its statement or revision, and records the note in the finding, so nothing resting on the finding needs review. It refuses a claimed or retired finding and an unsettled result, and spends no cycle. A result that contradicts a finding is recorded as a conflict over the two.

`known` lists the findings by topic: each with its revision, statement, support, state when not RESOLVED, and standing. It ends with the unresolved conflicts and the settled results that no finding rests on, directly or through what it rests on.

### search

```sh
"$tool" search salt melting temperature           # the best passages anywhere, one per node
"$tool" search '"frayed-end ceiling"' Baker        # an exact phrase in double quotes, plus words
"$tool" search CD NMR --only findings,nodes        # findings, nodes, log, notes, evidence, sources
"$tool" search Tyr walk --path doc --limit 20      # also a folder of source text, for this search
```

`search` ranks passages by keyword relevance (BM25), with light handling of plurals and verb endings and common words left out. It reads:
- **nodes,** each title and section separately, and **findings**, which rank a little higher than nodes saying the same;
- **the log,** entry by entry, and the **notes**: `question.md`, the hand-written sections of `map.md`, `reviews.md`, `synthesis.md` and `hypotheses.md`;
- **evidence** under `evidence/` and **sources**: the folders listed in `reasoning/search-paths.txt`, one per line relative to the repository root, plus any `--path`. Both are read as text in windows of 30 lines; files over 20 MB and files that aren't text (a PDF, say) are skipped, so give papers a text layer beside them.

Each result names the node with its kind, revision, state and title and the section that matched, or the file and line range, followed by the lines holding most of the words. A node appears once, with the other sections that matched. Search is read-only: it spends no cycle and works while a node has been edited outside the tool. It keeps an index in `.handoff/search.pickle` and rereads only files that changed; deleting the index is harmless.

`new` uses the same word matching to name existing nodes, or for a finding existing findings, whose titles share most of the new title's words, so a duplicate is noticed when it is created.

### claim, refresh, release

A claim reserves a node and takes a snapshot of the revisions of its premises and examined results. Only READY and NEEDS_REVIEW nodes can be claimed plainly. Any other state needs `--reopen`, and the refusal explains the state. To take over an abandoned claim, read the generation with `show`, then run `claim N014 --owner codex-e7f02b --reclaim GENERATION`. This fences out the old token even if that session returns.

`refresh N014 --claim TOKEN` takes a new snapshot and lists what moved. `release N014 --claim TOKEN --reason TEXT` gives up a claim without recording work. It spends no cycle, and the log keeps the reason.

### finish

`finish --draft FILE` takes the node's body, or the Result text alone, which replaces only the Result.
- `--outcome` defaults to `DONE`. Use `ASSUMED` for a working hypothesis taken as true for now, `OPEN` to leave a next operation (after decomposing, say), or `BLOCKED` to record a blocker and the condition for resuming.
- A conflict finished `DONE` needs `--wrong`: the disputed results it found wrong, or `none`.
- A finding is finished `DONE` or `ASSUMED`; retire it with `set` to withdraw it.
- `--depends` replaces the list of results the node uses.

The revision rises when the Result text changes, when the premise list or the verdict changes, or with `--material` when the evidence or assumptions change but the text does not. `--editorial` keeps it for a rewording. A revised result's previous version is archived in `.handoff/history/`. A draft that would drop an existing result is refused.

Finishing as `DONE` or `ASSUMED` needs:
- **a Result;**
- **every premise settled:** the refusal names each unsettled premise and child, and the work can be finished `OPEN` meanwhile;
- **nothing changed since the claim's snapshot:** finish refuses if a premise or examined result moved or newly appeared, unless this finish declares it with `--depends`. Read the change, run `refresh`, and finish again;
- **evidence files that exist,** if the body links any under `evidence/`.

The finish then writes `Checked` and `Evidence` from the present.

`finish --review REASON` records that the result stands after checking its current premises and evidence. It keeps the revision, updates `Checked` and `Evidence`, and appends the reason and what had moved to the node. Everything resting on the node that was waiting on it goes back to RESOLVED, so a review stops a change from spreading. A review is refused while a settled conflict has found the current revision wrong: revise the result, or dispute the verdict with a new conflict. With `--review`, `--depends` may only drop retired premises.

A successful finish spends one cycle in completion order. It logs the summary and every state change it caused elsewhere, as in `12. N005@2: summary → N001 NEEDS_REVIEW, N004 WAITING`, and regenerates the map and graph. Retrying an accepted finish returns its receipt without logging a second cycle, so keep the draft until you have that receipt. Unless the summary is given, the Result (or the next operation) becomes the log line.

### set

```sh
"$tool" set N017 --outcome BLOCKED --reason 'Waiting for the field data from the owner.'
"$tool" set N009 --outcome RETIRED --reason 'Superseded by N015. Revive if level 9 matters again.'
"$tool" set N011 --parent N015 --reason 'Same sub-question as N015.'
```

`set` blocks an open node, unblocks a blocked one, retires any node, or moves a node other than a finding. It refuses claimed nodes and loops, records the reason in the node, logs it with the state changes it causes, and spends no cycle. To rework a finished node, or revive a retired one, claim it with `--reopen` and finish it.

### show and related

The `show` packet holds the question, the map and the node, followed by the node's state, standing and the reasons for both, then each link in Required context.
- **A link to a result** such as `[Finding](N003.md#result)` expands to that node's state and current Result. If this node checked an older revision, the packet says so and points to the archived copy.
- **Other links:** small text files (up to 16 KiB) are included in full, while large inputs, external locations and other anchors stay as references.
- **Premises left out:** premises and disputed results not linked from Required context are listed with their state.

`related N014` lists the node's parent (or a finding's topic), children, premises or support (with the revision checked), disputed results, consumers, and the conflicts involving it. `related N014 --foundations` lists everything the result rests on, marking assumptions, contested results and unsettled ones. That list is the material for a result's limitations and the synthesis.

### synthesize

```sh
"$tool" synthesize --draft /tmp/synthesis.md
```

This writes `synthesis.md`, recording on its first line the revisions of the top-level results and findings it covers and a hash of `question.md`. The map's Tree block opens with the synthesis line:
- its state: RESOLVED, or NEEDS_REVIEW once a covered result moves, a new top-level result or finding appears or the question is edited;
- its standing: the standing of the answer.

The command refuses while a top-level result or finding is unsettled, unless `--provisional` is given. A provisional synthesis is shown as PROVISIONAL, and NEEDS_REVIEW once everything settles. Writing a synthesis isn't a cycle.

## Map and lint

The Tree block lists:
- the synthesis line, and a findings line: how many findings in how many topics, those not settled, and how many settled results no finding rests on;
- the work tree, with each node's computed state. Findings are left out; `known` lists them;
- the work queue: READY and NEEDS_REVIEW nodes with their titles and first reason, up to 15 each, then IN_FLIGHT, WAITING (with what each waits on) and BLOCKED in brief;
- unresolved conflicts and lint.

A finished subtree collapses to one line unless a result in it is contested. If the tree would still run past 80 lines, its deepest levels fold into counts by state, such as `(+10 below: 7 READY, 3 RESOLVED)`. `tree.py --check` prints the whole queue.

Errors cover:
- **damaged files:** headers that are missing, unknown, duplicated or malformed, and a node whose title doesn't match its filename;
- **broken or circular links:** a missing node, parent loops, and circular support (results resting on themselves, including through conflicts);
- **inconsistent revisions and verdicts:**
  - a result at revision 0, or a revision above 0 with no Result;
  - a `Checked` revision ahead of the result;
  - `Found wrong` on anything but a conflict finished `DONE`, or naming a result it does not dispute;
  - a conflict finished `DONE` without `Found wrong`;
- **malformed findings:** a parent, children, a missing topic, no support, or an outcome of `OPEN` or `BLOCKED`;
- **edits made outside the tool.**

Warnings cover an open node depending on a retired one, claims older than five cycles, and a Current picture in the map longer than 1,000 words.

Sections take free-form prose and further headings. The lint checks that a finished node has a Result beyond empty scaffolding, and that an open one has Done when, Next operation and Required context. It doesn't judge whether a result is true or well supported.

## Edits made outside the tool

The tool keeps a copy of every node file it writes, under `.handoff/written/`. On its first run in an investigation it takes the existing nodes as its own. A node file that differs from that copy, appeared without the tool or was deleted was edited outside it. While any unclaimed node is in that state, every command that changes the tree refuses and names the nodes. `show` and `related` still work, with a warning, and `tree.py` reports an error.

```sh
"$tool" restore          # every unclaimed node edited outside the tool
"$tool" restore N014     # one node, claimed or not
```

`restore` puts back the tool's last version with a change note. It first saves the edited file under `.handoff/outside/`, so its text can be reused as a draft. Edits to a claimed node do not block other agents: the claimant sorts them out with `restore` before finishing.

Keep the complete investigation, including `.handoff/`, on one shared local POSIX filesystem. The search index in `.handoff/search.pickle` is the one file there that needn't be kept or committed; the starter's `reasoning/.gitignore` leaves it out. The commands share a directory lock, and every command first completes any interrupted write from the file journal, so a fresh session can run `show` after an interruption. The cycle count lives in `.handoff/cycles.json`, and the map's budget line is redrawn from it, so saving an old copy of the map cannot roll it back. Back up the investigation as a unit, including the hidden directory.
