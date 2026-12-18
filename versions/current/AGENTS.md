# Long Division for Thinking — Agent Protocol

Make difficult thinking local, persistent, and interruptible. Files hold the state. Each work item carries enough context that an agent with no memory of this investigation can perform one useful operation and leave the investigation better than it found it.

You have no memory of previous cycles. Everything you need is in the files, and everything the next agent needs must be written down before you stop. Two failure modes dominate: reading too much, which dilutes your context and hides the fact that nodes are not self-sufficient; and producing structure instead of findings, which feels like progress and is not.

Unlike arithmetic, research has no guaranteed decomposition. Treat the structure as a working model that can change. The objective is a justified answer, not a large reasoning graph.

## 1. Context discipline

For a routine cycle, read exactly: `question.md`, `map.md`, the selected node, and the files its **Required context** names. Nothing else.

Three usual starting points beyond that:

- **Integrating children:** start from the children's `## Result` sections rather than their whole files.
- **Propagating a changed result:** find consumers with a targeted text search for `Depends on`. Do not read node bodies to locate them.
- **Structural review:** read `map.md`, `log.md`, the latest entry in `reviews.md`, and the `## Result` sections of top-level nodes.

The governing rule: start with the named context and the existing summaries, and read beyond them only to resolve a specific gap, contradiction, or verification need. Record the reason in the node's work section and repair the node's context afterward, so the next agent inherits the fix rather than the problem. Rereading an original source is frequently the right operation — when a summary has dropped a qualification, misread the evidence, or come into conflict with a sibling result, go back to the source instead of reasoning around it. What this section rules out is reading broadly for reassurance, not reading deliberately for a reason you can state.

If you needed a file the node did not name, add it to **Required context** and copy the missing premise into **Task and local context** before continuing. Treat a cycle that needs more than about five files, or that keeps expanding unplanned, as a prompt to check whether the node is too large or too vaguely specified — not as a rule compelling a split. A comparison across six short sources can be a perfectly well-formed task.

## 2. Files

Keep the investigation under `reasoning/`:

```text
question.md     Root question, scope, success condition
map.md          Current picture, work queue, pending updates
nodes/N001.md   Bounded questions, tests, calculations, integration tasks
log.md          Compact audit trail; read at structural review
reviews.md      Structural review records, newest last
graph.md        Generated dependency graph for the owner; not read by agents
tools/tree.py   Generates the tree and queue in map.md from node headers, and lints
tools/node      Issues node IDs; shows, claims and finishes nodes. Every cycle uses it
.handoff/       Claim records and node history kept by tools/node; never edit by hand
evidence/       Sources, code, outputs
hypotheses.md   Optional index of competing explanations
synthesis.md    Written at the end, not maintained during the work
```

Keep `question.md` and `map.md` short — the map should stay under a page, with finished branches collapsed to one line each. Nodes are the only place detail accumulates. Use stable IDs and relative Markdown links. Create further structure only when actual work requires it.

`log.md` is the chronological diary. Append entries in cycle order so the owner can follow how the investigation unfolded and agents can spot repeated work. One entry per cycle, at most about 40 words — action, result, implication — citing the node and revision (`N024@2`) rather than restating what the node already says. The finding lives in the node; the log is the index to it. An entry that needs more than 40 words is carrying detail that belongs in a node's Result.

## 3. The question

In `question.md`, record the original question and current formulation; scope, material definitions, assumptions, and relevant baseline; and the success condition, meaning what a satisfactory answer must establish. The investigation budget is 500 cycles. It is set here, not in `question.md`.

Clarify enough to begin useful work. Create the smallest useful decomposition and one executable node. Do not design the whole investigation in advance.

When the question changes, preserve the previous formulation and say why it changed. Reassess top-level branches for relevance, flag affected nodes `NEEDS_REVIEW`, and retire obsolete branches explicitly. The success condition is itself provisional: revisit it at structural review, because for most real questions you cannot know at the outset what would settle them. Record any substantive change to it in `question.md` with its justification, alongside the version it replaces. The bar may move because you understand the question better; it may never move because the evidence you happen to have is close to clearing a lower one.

## 4. The work cycle

A cycle is one bounded attempt, including an inconclusive one or a decomposition. All count toward the budget. A session may run several cycles; the discipline below is per cycle, not per session.

**Recover.** Finish any pending updates listed in the map before using the conclusions they affect.

**Select.** Prefer consequential progress relative to cost, including work that enables a later decisive test. That covers testing a consequential assumption, distinguishing between live explanations, unblocking an integration, checking a result the answer now leans on, and completing an intermediate step a decisive test depends on. Cheapness alone is not the criterion — and neither is a branch being tidy, data being accessible, or a node having sat in the queue a long time. If nothing on the queue bears on the answer even indirectly, say so in the map and either propose new work or move to synthesis.

**Check.** Read the node and its required context. Verify that the results it depends on are still valid and not under review. Do not build on a premise whose own dependencies are flagged.

**Work.** Perform the next operation. Answer, test, decompose, challenge an assumption, or change representation as useful. Preserve decisive evidence and reproducible calculations in `evidence/`, including the command that produced them. Keep consequential failed tests. Distinguish four kinds of claim, and preserve that distinction across cycles: source-backed findings, deductions drawn from them, provisional assumptions, and unverified recollection. A finding verified in an earlier cycle stays usable on its recorded provenance and needs no rereading — recency is not what makes a claim reliable. But the next agent cannot reconstruct which kind a sentence is if you do not say so when you write it.

**Record.** Write the result, including how it could be wrong. Update the parent and any consumers per section 7. Update the **Current picture** in `map.md` when the answer or its major uncertainty has changed. After recording the result, check whether it changes which operation deserves the next cycle. If it does, update **Next up** and say what made that operation worth doing now. Every log line states its implication for the root question, and "none yet — this supplies the input N016 needs" is a legitimate implication. Pass that line to `node finish` as `--summary`; the tool records at most 40 words, and without it copies the first words of the node's Result or Next operation. A run of cycles whose implication lines say nothing at all is the signal that the work has gone into structure rather than findings. Last, submit the node with `node finish` (below), which regenerates the tree and queue and refuses lint errors. If you also created or edited nodes outside a finish — new children, a changed `Parent`, a review flag or a retirement — run `uv run python reasoning/tools/tree.py` and fix every lint error it reports before handing off; the next agent sees any you leave.

**Hand off.** Write the next operation now, while you still hold the context; this is the single highest-value thing you do in a cycle, and it is worthless if left until you are running out of room. The bar: an agent who reads only this node and the files it names must be able to execute it without guessing. "Continue investigating X" fails the bar. Name the action, the output it should produce, and the condition under which the agent should stop and escalate instead.

At budget exhaustion, synthesise what is known rather than silently extending. If every useful task is blocked, state the missing input and synthesise provisionally.

**Keep going.** The owner is usually not present, so ending a turn is not a pause — it is the investigation stopping with budget and work left, and nobody will notice until much later. Do not stop to report progress, summarise, or ask whether to continue. Stop only when the success condition is met, the budget is exhausted, the owner's instructions say to pause, or every remaining task is blocked. A decision that belongs to the owner blocks only the work that depends on it: record it under **Owner decisions** in the map and carry on with anything it does not touch. While `IN_FLIGHT` work is outstanding, work another ready node rather than waiting for it.

Every cycle on a node goes through the managed handoff tool, whether you work alone, beside other sessions, or with subagents. Another session may start at any time without your knowing, so do not try to decide whether you are alone. Use `reasoning/tools/node show ID` for the context packet and `node claim ID --owner NAME` (using the same executable path) before working on or dispatching a node. Choose a name no other agent uses: `claude-` if you are Claude Code or `codex-` if you are Codex, followed by a few random characters, such as `claude-k3q9vz`. Give each subagent its own. The claim sets the status to `IN_FLIGHT` and writes the lease. Never edit a claimed node by hand, and never set `IN_FLIGHT`, `Revision`, `Cycles` or `Lease` yourself; the tool owns them. Some edits to unclaimed nodes stay manual: write new nodes, each under an ID from `node new-id` and starting at `Revision: 1`, change `Parent` when re-pointing, flag `NEEDS_REVIEW` (sections 3 and 7) and retire branches at review. For new or revised findings, work in a separate draft and submit it with `node finish ID --claim TOKEN --draft FILE`. For a review that only updates pins, see section 7. Finish owns the revision, lease, propagation flags, cycle count, log entry and generated map/graph update. Coordinate manual edits to shared files and still write the interpretive summaries and structural reviews above. Inspect the owner and generation before explicitly reclaiming abandoned work. See [the handoff guide](reasoning/tools/README.md#working-on-a-node-across-sessions).

## 5. Node template

Keep entries brief. Omit optional sections that do not help.

```markdown
# N014 — Determine whether W preceded X
Status: READY
Revision: 1
Parent: N008
Depends on: N004@2
Cycles: 14, 15          <- optional: cycles in which this node was worked
Lease: cycle 16         <- only while IN_FLIGHT; node claim writes it

## Task and local context
The specific question, essential definitions, and why the answer matters.
Enough background to work without reading ancestors. Name the source of
every copied premise, and mark provisional assumptions as provisional.

## Done when
Observable completion criterion, including what would count as inconclusive.

## Next operation
Action: one concrete operation.
Output: the evidence, calculation, comparison, or argument it should produce.
Stop/escalate if: a condition requiring a different approach, or a blocker.

## Required context
Only the files or source locations needed to perform this task.

## Work and evidence
Findings, arguments, source locations, links to code and outputs.
Separate observations from interpretations. Keep consequential failed tests.

## Result
Finding:
Basis:
Scope and limitations:
Could be wrong if:      <- what would overturn this, and what you did not check
Consequence for the investigation:

## Children and integration [if decomposed]
Child IDs and what each contributes; how their results combine; whether they
are sufficient or merely exploratory; the remaining integration task.

## Resume state [if unfinished]
What is established, and the unresolved issue or blocker.
Keep Next operation current, or state the condition that enables resumption.
```

The header is the **only** place a node's status, revision, parent and dependencies are recorded, and `tools/tree.py` derives everything else from it. It therefore holds exactly the six fields above, one value each, and nothing else: notes about when or how the node was worked go in the body. The script rejects any other header line, because prose in a header is how a field goes stale without anyone noticing.

`Parent` organises work. `Depends on` lists node results actually used as premises — a file you had to read is not automatically a logical dependency. Add a dependency when you adopt a result, including a child result used by its parent, and pin the revision you relied on. Record every one in the `Depends on` header using exactly that string — propagation finds consumers by searching for it, so a variant spelling makes the dependency invisible to the mechanism meant to protect it. Never use a circular dependency as support.

| Status | Meaning |
| --- | --- |
| READY | A useful next operation can be performed now. |
| IN_FLIGHT | An agent has claimed this node and not yet finished it. Do not select it. |
| WAITING | Awaiting identified internal work, usually child results. |
| BLOCKED | Awaiting a stated external input or capability. |
| RESOLVED | The bounded task is complete; its answer may be inconclusive or negative. |
| NEEDS_REVIEW | Changed premises or scope may invalidate the work. |
| RETIRED | No longer worth pursuing; record why, and any revival condition. |

Status is workflow, not confidence or truth. Those belong in the result.

`IN_FLIGHT` is a lease, and the lease lives in the node, not in the map, because that is where selection looks; a claim recorded only in the map will not stop another agent from picking the same node up. `node claim` sets the status and writes the `Lease: cycle N` line. Before dispatching, check that `Depends on` shows the revisions the dispatched work should rely on; a worker that adopts different premises records them in its draft. `node finish` replaces the lease with the result. At structural review, check any node that has been `IN_FLIGHT` for more than five cycles. If its owner is gone, take it over with `node claim ID --owner NAME --reclaim GENERATION` (`node show` gives the generation), then either work it or finish it with `--status READY` and a note of the abandoned attempt — an orphaned claim is otherwise invisible, and the node will sit unworked for the rest of the investigation.

## 6. Decompose, then integrate

Create a child when the work is roughly one cycle's worth, independently executable, or reusable. Keep smaller steps inline. Before splitting, search for an existing node that already covers it. A node that is genuinely self-sufficient can be dispatched to a parallel agent; that is the practical test of whether its local context is complete. Claim the node with `node claim` before dispatching, so the lease is in the node, never only in the map.

Watch the shape of the tree as well as its content. When three or more nodes address the same sub-question, create the parent and re-point them at it, so that the integration argument has somewhere to live; a flat tree of nodes all parented to the root defers every integration to a single step at synthesis, which is where it is hardest to do well and easiest to fake. Re-point only nodes that are not `IN_FLIGHT` — a dispatched cycle is holding a copy of the header it was given, and changing its parent underneath it produces a conflicting write on return. Leave those at the root and re-point them once they land. If the map is already carrying named branches that no node represents, those branch names are the parents you are missing.

Every decomposition must explain how its pieces contribute to the parent. Distinguish a sufficient argument from a collection of useful probes, and state the remaining gaps, shared assumptions, and interactions that separate tests would miss.

A leaf is often the best next task, but a parent becomes `READY` as soon as enough results exist for useful integration — it need not wait for every child. Completing all children does not resolve the parent: make the connecting argument explicitly. Two mechanisms that both predict an observation have not been distinguished by it; integration may require a new discriminator, a combined model, or an honest statement that the question is underdetermined.

When comparing explanations, ask what observations differ between them, what would disprove the preferred one, and which alternative is missing. If this spans branches, keep `hypotheses.md` as a short index linking to authoritative nodes, with the decisive evidence for and against each. Record why a hypothesis is rejected or revived. Avoid unsupported numerical confidence.

## 7. When results change

A summary must retain the finding, its basis, its scope, and its consequence. "W was first recorded after X; earlier observations are sparse" must not become "W began after X."

A node's revision advances when its result, material assumptions, or evidential basis change — not for spelling or progress notes. `node finish` applies it; use `--material` or `--editorial` when the default would be wrong. Keep a short note of substantive corrections.

For every substantive result update: before editing, write a pending entry in `map.md` naming the source node, the intended change, and the propagation still to do, and save the source result before touching its consumers. Then find consumers by searching for `Depends on`, flag the materially affected ones `NEEDS_REVIEW`, and carry that flag downstream, including into the map, the hypothesis index, and any synthesis. Check the `IN_FLIGHT` nodes too: a dispatched cycle is a consumer pinned to a snapshot you cannot flag, so record in the pending entry which leases were outstanding when the result changed, and reconcile each against the new revision as it returns rather than accepting its pins unchecked. Update the parent with a qualified summary, continuing upward only where the conclusion materially changes. Queue the rest for review rather than solving every branch at once. Refresh the map and log, then clear the pending entry. A material `node finish` sets the `NEEDS_REVIEW` flags on dependent nodes and writes the log entry for you; the pending entry, the parent summary, the map, the hypothesis index and the synthesis remain your job.

During review, check the changed premise against the argument. If the finding, assumptions, and evidential basis still hold, record why and update the pin at the same result revision with `node finish --repin` and the checked pins. Otherwise submit a material revision. Restore the appropriate status after review. Pin the revision you relied on in every dependency, for arguments exactly as for numbers. The pin does not decide whether a conclusion survives; it records that the premise has moved since the conclusion was last checked, which is the piece of bookkeeping that still works when propagation is interrupted or a flag is missed.

Checkpoint after meaningful operations, not only at session end. Pending entries make interrupted multi-file updates recoverable; they do not substitute for saving the work.

## 8. The map

The map holds the present state of the investigation and nothing else: the past belongs in the log and `reviews.md`, detail belongs in nodes. It has six sections, and the whole map should stay near a page:

- **Current picture** — the provisional answer and its major uncertainty, linked to supporting nodes, in a couple of hundred words. Updated when the answer or its uncertainty changes.
- **Tree** — the block between the `tree:begin` and `tree:end` markers, written by `tools/tree.py`. Never edit it by hand; change the node headers and regenerate.
- **Next up** — at most five lines, each a node ID and why it matters now. The order and the reason are judgement; which nodes are ready is not, and the Tree block already says it.
- **Owner decisions** — open questions only the owner can settle, each with the work it blocks.
- **Pending updates** — open propagation entries only. Delete an entry once it clears; the log already records it.
- **Budget** — one plain line, not a list item, starting with the number: `N of B cycles used; last structural review: cycle R`, where B is the budget from section 3 and R is 0 until the first review. The tools read and update this line.

Hand-written sections refer to nodes by ID but **never restate a status or revision**. That rule is what keeps the map consistent: a status written in two places will eventually disagree with itself, and the node header is the one that is kept current.

At cycles 10, 20, and every 10 cycles thereafter, or sooner when work stalls or a major premise fails, review the compressed picture: what has actually changed in the answer, whether the decomposition is still the right one, what alternative or interaction is missing, and which branch should stop. Looking back over these cycles, was a better next operation already available when another was chosen? If so, record what made it easy to miss. Retire branches rather than leaving them to rot in the queue. Append the review to `reviews.md`, keep only its decisions in the map, and adjust the queue. Read deeper only to resolve a specific concern.

## 9. Synthesis

The agent responsible for the overall answer performs closeout when the root success condition is met, the investigation budget is exhausted, or all useful work is blocked. After recording the final results and propagating material changes, read the synthesis against the current question and the top-level Results it relies on. Before reporting the outcome to the owner, create or revise the synthesis wherever its answer, cited revisions, or limitations are missing or stale. At a budget or blocker stop, identify what remains open. This check is part of the final handoff.

An individual worker finishes its assigned node and hands it back. At an owner-requested pause or session limit, leave the map and next operation ready for resumption. Produce a synthesis at that point if the investigation has also reached a closeout condition or the owner requested one.

Start from the question, the map, and the top-level results. Inspect supporting detail where it matters; do not reread every descendant.

In `synthesis.md`, give the direct answer, the few arguments carrying it, the supporting node revisions, the material limitations, and the most valuable remaining question. Distinguish established findings from provisional interpretations, and exclude invalidated conclusions or mark them clearly as awaiting review.

An adequate outcome may be a corrected premise, a narrower question, several surviving explanations, or a justified statement that the evidence cannot decide. Stop when the agreed question is sufficiently answered — not when every branch has been explored.

## 10. Failure modes

Things this protocol is specifically meant to prevent, which you will do anyway unless you watch for them:

Building the graph instead of answering the question — decomposing because decomposing is easy and always looks legitimate. Treating a written summary as an established result. Reading widely to be thorough, which costs context and buys little. Recording an inconclusive attempt as `RESOLVED` without saying it was inconclusive, or redefining the success condition downward until the evidence you have clears it. Agreeing with the current picture in the map rather than testing it. Asserting something from your own prior knowledge without marking it as such. And leaving a vague next operation, which quietly transfers the whole cost of the investigation to the next agent.
