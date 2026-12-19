# v0.4 design: computed state for hypotheses, evidence and knowledge

Status: implemented as v0.4 in `versions/current` · Revision 4 · v0.3 is archived in `versions/v0.3`

## Revision 4: after a long v0.2 investigation

Revision 3 was built and tested, then compared with the record of an ~850-cycle investigation run on v0.2. That record confirmed the drift computed state removes — free-text statuses, a map and nodes that disagreed, a queue naming a node that did not exist — but showed that most of the machinery built around it addressed problems the record barely contained: the tree was shallow and mostly flat. Its real gap was knowledge: findings recurred across rounds of work without being consolidated, and the map's current picture grew into an append-only history. Revision 4 keeps the engine and changes what the agent sees and records:

- **Fewer states.** HELD is merged into WAITING: a finished result waiting on an unsettled premise shows as WAITING, with what it waits on. The precedence is unchanged.
- **One kind of dispute.** Challenges are folded into conflicts. A conflict disputes one result or several, and is settled DONE with `Found wrong:` naming the results it found wrong, or `none`. An open conflict over one result contests it, and a settled one that found it right is listed as withstood. The rest of the defeat rule is unchanged.
- **Findings.** A finding is a node with `Kind: finding`, a topic and no parent, stating one piece of knowledge and resting on the settled results that support it. `node support` adds support without changing its statement or revision; `node known` lists findings by topic with their standing and the settled results no finding rests on. The synthesis answers to the findings as well as the top-level results.
- **Search.** `node search` ranks passages by keyword (BM25, standard library only) across node sections, findings, the log, the map's hand-written sections, evidence and any source folders listed in `search-paths.txt`, with an index cached per file. `node new` names existing nodes with much the same title. Retrieval by meaning is left to an optional add-on.
- **A bounded map.** The work queue lists titles and caps each list; deep trees fold into counts; the tool warns when the Current picture passes 1,000 words.
- **Shorter instructions,** with v0.2's text as the base, a section on findings, and a rule that a closed question starts a new investigation rather than a new version.

The sections below give revision 3's reasoning. Where they mention challenges, verdicts or HELD, read conflicts, `Found wrong` and WAITING; the tool guide and the agent instructions describe the current behaviour.

## Why

v0.3 stores each node's workflow state in its header, and a change to one node is pushed into others. A revised result writes `NEEDS_REVIEW` into every consumer, and a claim writes `IN_FLIGHT` into the node. Mokhov, Mitchell and Peyton Jones (*Build Systems à la Carte*, 2018) call this a **dirty bit**, and they name its flaw. Early cutoff means clearing the bit after a step that left its result unchanged, which fails because "the dependent cells have already been recursively marked dirty". That is the dead end the v0.3 fixes kept patching: the empty `--repin` exception, the first-result special case, `--reconciled`.

v0.4 uses **verifying traces** instead. Each result records the versions of what it rests on: other results, and the evidence files. Its state is computed when needed, by comparing that record with the present. Doyle's truth maintenance system rests on the same principle: "the only real component of thought is the current set of reasons — the attitudes such as beliefs arise from the set of reasons, and have no independent existence". Nothing computed is stored, so nothing computed can go stale. The record only grows. An argument, a challenge or a conflict is added to it, and nothing is erased.

The aim is **fewer interactions, not fewer concepts**. Each concept follows from the stored records in one way, and no flag is carried from node to node.

**Out of scope.** In the v0.3 test run, the agent reasoned in one context and recorded the nodes afterwards. This design concerns how sound the record is, not how the workflow is used.

## Knowledge, hypotheses and evidence

An investigation's record holds claims of different epistemic kinds. v0.4 makes the kinds the tool can tell apart explicit.

- **A finding** is a node finished as `DONE`. The agent holds the task settled on its premises and evidence. An inconclusive or negative answer is still a finding, if the result says so.
- **A working assumption** is a node finished as `ASSUMED`: a hypothesis adopted as true for now. Results resting on it can be resolved, but they are shown as *conditional* on it. The synthesis can then say, by computation and not only in prose, which assumptions its answer depends on. This is a small version of de Kleer's assumption-based TMS, which labels every datum with the assumptions it rests on.
- **Evidence** is the set of files under `evidence/` that a node's body links to: data, code and outputs. Their content is hashed when the node is finished. Evidence regenerated with different content sends the finding to review. Build systems call such files "untracked dependencies" until they are tracked.
- **A challenge** is a node that disputes one result. It comes from Doyle's dialectical arguments and from Kunz and Rittel's IBIS, where doubting an answer raises a new issue linked to it. An upheld challenge defeats the revision it examined. A rejected one leaves the result standing, and the scrutiny stays on record.
- **A conflict** is a node recording that two or more results disagree, when the record cannot yet say which holds. Following de Kleer, a contradiction does not force a retraction. It marks what is affected: the parties, and everything resting on them, are shown as *contested* until the conflict is resolved. Work continues, because some conflicts cannot be settled now. Such a conflict is `BLOCKED`, with the condition that would settle it. When it is resolved, it may name the parties it found wrong, and those are defeated as by an upheld challenge.

Two things are computed for every node:

- **The workflow state** says what can be done next: READY, WAITING, IN_FLIGHT, HELD, NEEDS_REVIEW, RESOLVED, BLOCKED or RETIRED.
- **The standing** says how far a result can be relied on: *established*, *conditional on* certain assumptions, *contested by* certain conflicts, or *provisional*. Standing is not a judgement of truth. It reports what the record shows a result to rest on.

## Stored records

The tool writes the header and the agent writes the body, as in v0.3.

| Field | Set by | Meaning |
|---|---|---|
| `Outcome` | Agent, through `finish`, `set` or `new` | The agent's judgement: `OPEN`, `DONE`, `ASSUMED`, `BLOCKED` or `RETIRED`. It is not called Status, so the file never claims a live state |
| `Revision` | Tool | The version of the result. 0 means no result yet. It rises by one when the Result text changes (unless `--editorial`), when the premises change, or with `--material` |
| `Parent` | Agent | The node's place in the decomposition |
| `Depends on` | Agent | Bare IDs: the results this node uses or, for an open node, what its next operation needs |
| `Challenges` | Agent, at `new` | For a challenge: the one result it disputes |
| `Conflicts` | Agent, at `new` | For a conflict: the two or more results that disagree |
| `Verdict` | Agent, through `finish --verdict` | For a finished challenge: `UPHELD` or `REJECTED`. For a finished conflict: `RECONCILED`, or the parties it found wrong |
| `Checked` | Tool, at every finish | The revisions of the premises and examined results that the agent had in front of it, such as `N002@1, N005@2` |
| `Evidence` | Tool, at every finish | Each linked evidence file with its content hash |
| `Cycles` | Tool | As in v0.3 |

**A node's premises** are its `Depends on` list plus its children that are not retired, challenges or conflicts. A parent's result integrates those children. Challenges and conflicts may sit anywhere in the tree for organisation, but they are never implicit premises.

**Examined results** are a challenge's target and a conflict's parties. The node records the revision it looked at, but its own standing does not rest on them.

**A result is settled** when its Outcome is `DONE` or `ASSUMED` and, leaving any claim aside, its computed state is RESOLVED. A claim changes how a node is shown, not whether it is settled.

**A revision is defeated** when the challenge or conflict that defeats it is itself finished `DONE` and settled, and examined exactly that revision. In a challenge the verdict is `UPHELD`. In a conflict the party is among those the verdict names.

## Computed workflow state

States are computed in dependency order: a node's premises, and the challenges and conflicts examining it, come before the node itself. In each table, the first row that applies wins.

**`OPEN` nodes**

| State | Condition |
|---|---|
| IN_FLIGHT | A live claim exists |
| WAITING | Something in `Depends on` has no result yet (revision 0), or is a finished result that is not settled |
| READY | Otherwise. A premise that is open but has a provisional result is noted, not waited on |

A parent that decomposes lists in `Depends on` the children its next operation needs, and waits for exactly those.

**`DONE` and `ASSUMED` nodes**

| State | Condition |
|---|---|
| IN_FLIGHT | A live claim exists: the node has been reopened or is under review |
| HELD | A premise is not settled. Or a challenge or conflict that would defeat the current revision has its verdict but is not settled. Nothing can be done here until those settle, and then early cutoff decides |
| NEEDS_REVIEW | The current revision is defeated. Or a premise has a newer revision than the one checked. Or a premise is missing from `Checked`, such as a child created or revived later. Or a checked premise has been retired or dropped. Or an evidence file has changed or disappeared |
| RESOLVED | Otherwise: everything checked is current |

HELD comes before NEEDS_REVIEW, for two reasons:
- A review needs settled premises, so showing NEEDS_REVIEW would send an agent to work it cannot finish.
- Mokhov et al. call the result minimality: each result is reviewed at most once per change. It also avoids their "Frankenbuild", a result checked against a mixture of old and new inputs. Take X resting on A and B, where B also rests on A. When A changes, X waits until B has been reviewed. It is not reviewed against the new A alongside a B still built on the old one.

**`BLOCKED` and `RETIRED`** nodes show their stored outcome as their state, except that a live claim shows as IN_FLIGHT.

**A claim never holds up consumers.** Reworking a node is visible on the node itself. Its consumers react only to how the rework ends, so an abandoned claim stalls only its own node.

## Computed standing

Standing is computed for every node with a result.

- **Foundations:** a node's foundations are its premises and, recursively, theirs. This is Doyle's term.
- **Conditional on:** the node itself, and any of its foundations, that are `ASSUMED`.
- **Contested by:** every unresolved (`OPEN` or `BLOCKED`) conflict whose parties include the node or one of its foundations.
- **Provisional:** the node, or one of its foundations, is not settled.
- **Established:** none of the above applies.
- **Withstood:** rejected challenges that examined the current revision. This is reported alongside the standing as scrutiny on record, and is not a standing of its own.

Standing does not affect the workflow. A contested or conditional result can be built on, but everything built on it inherits the standing, and the synthesis shows it.

## Rules the tool enforces

1. **No circular support.** The graph formed by premise links (`Depends on`, and parents to their integrated children) and examination links (`Challenges`, `Conflicts`) has no cycle. `new`, `set --parent` and `finish --depends` refuse a link that would close one. So a challenge cannot rest on what it disputes, two results cannot challenge each other, and computing state in dependency order always terminates.
2. **What finishing as `DONE` or `ASSUMED` needs:**
   - the node has a result;
   - every premise is settled;
   - nothing examined has been revised since the claim began;
   - a challenge or conflict gives a verdict, while other nodes give none.

   A branch that cannot be settled now is finished `DONE` with an inconclusive result and the condition that would settle it, or retired with that condition. `BLOCKED` is for work that will resume when an input arrives.
3. **Checked means seen.** A claim takes a snapshot of the revisions of the node's premises and examined results. A finish refuses if any of them has moved since then, or if a premise has appeared since, such as a child created during the claim, unless the finish declares it with `--depends`. In both cases the refusal names what changed. `node refresh` takes a fresh snapshot without giving up the claim. The finish writes `Checked` from the snapshot. Agents never type pins.
4. **Outcomes change only through the tool.** `set` may block an open node, return a blocked node to open, or retire any unclaimed node. Reworking a resolved or retired node needs `claim --reopen`, and a reopened node's outcome changes only at its finish.
5. **A review cannot overrule a defeat.** While the current revision is defeated, `--review` is refused. The answer is to revise the result, or to challenge the challenge. A defeated challenge goes to NEEDS_REVIEW, so the result it had held returns to HELD until someone revises the challenge or retires it.

The v0.3 safeguards against damaged files carry over:
- valid headers;
- detection of edits made outside the tool;
- the recovery journal, receipts and archived history;
- the cycle count;
- the issuing of IDs.

## Commands

| Command | What it does |
|---|---|
| `node show ID` | The context packet. It opens with the node's state, its standing and the reasons for both, and does the same for every premise and examined result it expands |
| `node related ID [--foundations]` | Lists the parent, children, premises, examined results, consumers, and the challenges and conflicts involving the node. `--foundations` lists everything the result rests on, marking assumptions, contested results and unsettled results: the list of limitations a synthesis needs |
| `node new --parent ID --title T --draft F [--depends IDS] [--challenges ID \| --conflicts IDS] [--claim NAME]` | Creates a node. With a draft that has a Result, the node starts at revision 1 |
| `node claim ID --owner NAME [--reopen] [--reclaim]` | Reserves a node and takes its snapshot. `--reopen` is needed when the node is RESOLVED or RETIRED |
| `node refresh ID --claim TOKEN` | Takes a fresh snapshot, keeping the claim |
| `node finish ID --claim TOKEN --summary LINE` with `--draft F` or `--review REASON` | Records the work. With `--draft`, the outcome is given by `--outcome` (default `DONE`), plus `--verdict`, `--depends`, and `--editorial` or `--material`. `--review` says the result stands after checking the snapshot: it updates `Checked` and `Evidence` and keeps the revision. This is the early cutoff. Alongside it, `--depends` may only drop retired premises |
| `node release ID --claim TOKEN --reason TEXT` | Gives up a claim without recording any work. No cycle is spent |
| `node set ID --outcome OPEN\|BLOCKED\|RETIRED --reason TEXT`, or `--parent ID` | Unclaimed nodes only |
| `node synthesize --draft F [--provisional]` | Writes `synthesis.md`, described below |
| `node restore` | Undoes an edit made outside the tool, as in v0.3 |

**Every writing command records transitions.** It computes every node's state before and after, and records the changes in the log and the receipt, such as "→ N001 NEEDS_REVIEW, N004 HELD". This is the counterpart of Doyle's TMS signalling every change of status. Without it, computed state leaves no trace of when a node changed. `new` prints only the new ID on stdout, since scripts capture it, and reports its state changes on stderr.

## The synthesis

`node synthesize` writes `synthesis.md` and records, in a comment at its top:
- its premises, which are the top-level nodes except those retired, challenges and conflicts, with their revisions;
- a hash of `question.md`.

The synthesis is computed like a `DONE` node. Editing the question sends it to NEEDS_REVIEW; Mokhov et al. call this self-tracking, because the task definition is an input too. The answer's standing is the synthesis's standing: established, conditional on the listed assumptions, or contested by the listed conflicts. The Tree block in the map opens with that line, and it replaces claims such as "synthesis is current to N005@2" written by hand.

If a premise isn't settled, the command refuses unless `--provisional` is given, and the synthesis is then shown as provisional. Writing a synthesis isn't a cycle.

## Instructions for agents

`CLAUDE.md` and `AGENTS.md` shrink to the judgement calls. The tool's messages explain the mechanics when they matter. Points that stay or are new:

- Depend on the node that summarises what you need, not on its deep leaves (Doyle §5). Integrating parents are where early cutoff happens.
- Keep evidence in `evidence/` and link it from the node, so the finding is reviewed when the evidence changes.
- Record a working hypothesis as `ASSUMED`, not `DONE`.
- Dispute a result with a challenge, rather than by working around it.
- Record a disagreement you cannot settle as a conflict, `BLOCKED` with the condition that would settle it, and carry on.

## Scenarios

The tests encode each of these.

| Scenario | Result |
|---|---|
| Decompose P into A and B; P depends on both | P is WAITING, then READY once both have results. P finishes `DONE`, recording `Checked: A@1, B@1` |
| A revised to r2 | P is NEEDS_REVIEW; X, resting on P, is HELD |
| P reviewed with `--review` | P is RESOLVED at r1, and X is RESOLVED with no action |
| P revised to r2 instead | X is NEEDS_REVIEW |
| Diamond: X rests on A and B, B rests on A; A revised | B is NEEDS_REVIEW. X is HELD until B settles, then reviewed once |
| X rests on assumption H | X is RESOLVED, conditional on H, and so is the synthesis |
| Challenge C examines H@1, `UPHELD` | H is NEEDS_REVIEW and `--review` is refused; X is HELD. Revising H answers C |
| Challenge D examines C@1, `UPHELD` | C is NEEDS_REVIEW; H is HELD until C is revised or retired |
| Challenge examines P@1, `REJECTED` | P is RESOLVED, having withstood the challenge |
| Challenge or conflict filed as a child | Allowed, but not integrated by its parent |
| A challenge resting on what it disputes | Refused: circular support |
| Conflict K over A and B, `BLOCKED` until new data | A, B and everything resting on them, the synthesis included, are contested by K. The workflow is unaffected |
| K finished `DONE`, verdict B | Contest lifted; B NEEDS_REVIEW, its consumers HELD |
| K finished `DONE`, `RECONCILED` | Contest lifted; nothing defeated |
| An evidence file linked from P is regenerated with different content | P is NEEDS_REVIEW. If the result stands, `--review` records the new hash |
| Question edited | The synthesis is NEEDS_REVIEW |
| A child resolved during the parent's claim | The parent's finish is refused; it runs `refresh`, then finishes |
| A claim on P abandoned | P shows IN_FLIGHT with an age warning; its consumers are unaffected |
| A checked child retired after the parent finished | The parent is NEEDS_REVIEW, and its review drops the child |

## Removed from v0.3

- **Stored state:** the `Status` and `Lease` headers, claims written into node files, flags written into consumers, and the sections added to keep flagged nodes valid.
- **Workarounds for stored flags:**
  - `--repin` and its exceptions;
  - `--reconciled`;
  - the first-result special case and its notice;
  - refusals to add a child under a resolved parent.
- **Checks that no longer apply:** stale-pin checks that depend on status, and the "WAITING on nothing" warning.

## Costs and risks

- **Stricter resolution.** Nothing can be finished `DONE` on an unsettled premise. Use `ASSUMED` when a working assumption is the honest description.
- **Every parent integrates every child.** Retire children the answer doesn't need. In a deep tree, a change at a leaf brings a review at each level above it. Early cutoff keeps those reviews cheap.
- **Early cutoff depends on judgement.** Only `--review` and `--editorial` stop a change spreading, where a build system would compare content. An agent that rewrites a result needlessly sends reviews downstream.
- **Evidence hashing is exact.** An output regenerated with a trivial difference, such as a timestamp, sends its findings to review. Keep evidence outputs deterministic, or answer with `--review`.
- **Live state isn't in the files.** It is in the map, `show` and `related`. An agent that reads node files and bypasses the tool can miss a review.
- **No migration.** v0.3 investigations stay on the archived v0.3 tools.
- **The design was checked by hand.** So the tests also run long random sequences of commands against these invariants:
  - every RESOLVED node has all its checks current, recursively;
  - `--review` never makes another node's state worse;
  - state is a function of the stored records alone;
  - there is no dead end: every unsettled node that isn't BLOCKED has a command that moves it on.

## Deferred

- **Full ATMS contexts.** These explore several sets of assumptions at once. de Kleer notes the ATMS suits problems where all solutions are wanted, which these investigations rarely need.
- **Several alternative justifications for one result.** These are Doyle's multiple justifications. In v0.4, a result rests on one premise list.

## References

- de Kleer, J. (1986). An assumption-based TMS. *Artificial Intelligence* 28(2), 127–162.
- Doyle, J. (1979). A truth maintenance system. *Artificial Intelligence* 12(3), 231–272.
- Kunz, W. and Rittel, H. W. J. (1970). *Issues as elements of information systems.* Working Paper No. 131, Institute of Urban and Regional Development, University of California, Berkeley. https://escholarship.org/uc/item/5cj786v8
- Mokhov, A., Mitchell, N. and Peyton Jones, S. (2018). Build systems à la carte. *Proceedings of the ACM on Programming Languages* 2(ICFP), Article 79. https://doi.org/10.1145/3236774
