# Long Division for Thinking — Agent Protocol

Make difficult thinking local, persistent, and interruptible. Files hold the state. Each work item carries enough context that an agent with no memory of this investigation can perform one useful operation and leave the investigation better than it found it.

You have no memory of previous cycles. Everything you need is in the files, and everything the next agent needs must be written down before you stop. Two failure modes dominate: reading too much, which dilutes your context and hides the fact that nodes are not self-sufficient; and producing structure instead of findings, which feels like progress and is not.

Unlike arithmetic, research has no guaranteed decomposition. Treat the structure as a working model that can change. The objective is a justified answer, not a large reasoning graph.

## 1. Context discipline

For a routine cycle, read exactly: `question.md`, `map.md`, the selected node, and the files its **Required context** names. Nothing else.

Three usual starting points beyond that:

- **Integrating children:** start from the children's `## Result` sections rather than their whole files.
- **Propagating a changed result:** find consumers with a targeted text search for `Depends on`. Do not read node bodies to locate them.
- **Structural review:** read `map.md`, `log.md`, and the `## Result` sections of top-level nodes.

The governing rule: start with the named context and the existing summaries, and read beyond them only to resolve a specific gap, contradiction, or verification need. Record the reason in the node's work section and repair the node's context afterward, so the next agent inherits the fix rather than the problem. Rereading an original source is frequently the right operation — when a summary has dropped a qualification, misread the evidence, or come into conflict with a sibling result, go back to the source instead of reasoning around it. What this section rules out is reading broadly for reassurance, not reading deliberately for a reason you can state.

If you needed a file the node did not name, add it to **Required context** and copy the missing premise into **Task and local context** before continuing. Treat a cycle that needs more than about five files, or that keeps expanding unplanned, as a prompt to check whether the node is too large or too vaguely specified — not as a rule compelling a split. A comparison across six short sources can be a perfectly well-formed task.

## 2. Files

Keep the investigation under `reasoning/`:

```text
question.md     Root question, scope, success condition, budget
map.md          Current picture, work queue, pending updates
nodes/N001.md   Bounded questions, tests, calculations, integration tasks
log.md          Compact audit trail; read at structural review
evidence/       Sources, code, outputs
hypotheses.md   Optional index of competing explanations
synthesis.md    Written at the end, not maintained during the work
```

Keep `question.md` and `map.md` short — the map should stay under a page, with finished branches collapsed to one line each. Nodes are the only place detail accumulates. Use stable IDs and relative Markdown links. Create further structure only when actual work requires it.

`log.md` earns its place by one job: detecting that you have gone round in circles or retried a dead end. One line per cycle — action, result, implication.

## 3. The question

In `question.md`, record the original question and current formulation; scope, material definitions, assumptions, and relevant baseline; the success condition, meaning what a satisfactory answer must establish; and the cycle budget.

Clarify enough to begin useful work. Create the smallest useful decomposition and one executable node. Do not design the whole investigation in advance.

When the question changes, preserve the previous formulation and say why it changed. Reassess top-level branches for relevance, flag affected nodes `NEEDS_REVIEW`, and retire obsolete branches explicitly. The success condition is itself provisional: revisit it at structural review, because for most real questions you cannot know at the outset what would settle them. Record any substantive change to it in `question.md` with its justification, alongside the version it replaces. The bar may move because you understand the question better; it may never move because the evidence you happen to have is close to clearing a lower one.

## 4. The work cycle

A cycle is one bounded attempt, including an inconclusive one or a decomposition. All count toward the budget. A session may run several cycles; the discipline below is per cycle, not per session.

**Recover.** Finish any pending updates listed in the map before using the conclusions they affect.

**Select.** Prefer consequential progress relative to cost, including work that enables a later decisive test. That covers testing a consequential assumption, distinguishing between live explanations, unblocking an integration, checking a result the answer now leans on, and completing an intermediate step a decisive test depends on. Cheapness alone is not the criterion — and neither is a branch being tidy, data being accessible, or a node having sat in the queue a long time. If nothing on the queue bears on the answer even indirectly, say so in the map and either propose new work or move to synthesis.

**Check.** Read the node and its required context. Verify that the results it depends on are still valid and not under review. Do not build on a premise whose own dependencies are flagged.

**Work.** Perform the next operation. Answer, test, decompose, challenge an assumption, or change representation as useful. Preserve decisive evidence and reproducible calculations in `evidence/`, including the command that produced them. Keep consequential failed tests. Distinguish four kinds of claim, and preserve that distinction across cycles: source-backed findings, deductions drawn from them, provisional assumptions, and unverified recollection. A finding verified in an earlier cycle stays usable on its recorded provenance and needs no rereading — recency is not what makes a claim reliable. But the next agent cannot reconstruct which kind a sentence is if you do not say so when you write it.

**Record.** Write the result, including how it could be wrong. Update the parent and any consumers per section 7. Update the **Current picture** in `map.md` when the answer or its major uncertainty has changed; otherwise leave the map alone and record the progress in the node and the log. Every log line states its implication for the root question, and "none yet — this supplies the input N016 needs" is a legitimate implication. A run of cycles whose implication lines say nothing at all is the signal that the work has gone into structure rather than findings.

**Hand off.** Write the next operation now, while you still hold the context; this is the single highest-value thing you do in a cycle, and it is worthless if left until you are running out of room. The bar: an agent who reads only this node and the files it names must be able to execute it without guessing. "Continue investigating X" fails the bar. Name the action, the output it should produce, and the condition under which the agent should stop and escalate instead.

At budget exhaustion, synthesise what is known rather than silently extending. If every useful task is blocked, state the missing input and synthesise provisionally.

## 5. Node template

Keep entries brief. Omit optional sections that do not help.

```markdown
# N014 — Determine whether W preceded X
Status: READY
Revision: 1
Parent: N008
Depends on: N004@2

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

`Parent` organises work. `Depends on` lists node results actually used as premises — a file you had to read is not automatically a logical dependency. Add a dependency when you adopt a result, including a child result used by its parent, and pin the revision you relied on. Record every one in the `Depends on` header using exactly that string — propagation finds consumers by searching for it, so a variant spelling makes the dependency invisible to the mechanism meant to protect it. Never use a circular dependency as support.

| Status | Meaning |
| --- | --- |
| READY | A useful next operation can be performed now. |
| IN_FLIGHT | A cycle has been dispatched against this node and has not returned. Do not select it. |
| WAITING | Awaiting identified internal work, usually child results. |
| BLOCKED | Awaiting a stated external input or capability. |
| RESOLVED | The bounded task is complete; its answer may be inconclusive or negative. |
| NEEDS_REVIEW | Changed premises or scope may invalidate the work. |
| RETIRED | No longer worth pursuing; record why, and any revival condition. |

Status is workflow, not confidence or truth. Those belong in the result.

`IN_FLIGHT` is a lease, and the lease lives in the node, not in the map. Before dispatching, write the status, the cycle number, and the dependency revisions the dispatched work is pinned to into the node itself, because that is where selection looks; a claim recorded only in the map will not stop another agent from picking the same node up. The returning cycle overwrites the lease with its result. At structural review, revert any node that has been `IN_FLIGHT` for more than ten cycles to `READY` with a note of the abandoned attempt — an orphaned claim is otherwise invisible, and the node will sit unworked for the rest of the investigation.

## 6. Decompose, then integrate

Create a child when the work is roughly one cycle's worth, independently executable, or reusable. Keep smaller steps inline. Before splitting, search for an existing node that already covers it. A node that is genuinely self-sufficient can be dispatched to a parallel agent; that is the practical test of whether its local context is complete. Write the `IN_FLIGHT` lease into the node before dispatching, never only into the map.

Watch the shape of the tree as well as its content. When three or more nodes address the same sub-question, create the parent and re-point them at it, so that the integration argument has somewhere to live; a flat tree of nodes all parented to the root defers every integration to a single step at synthesis, which is where it is hardest to do well and easiest to fake. Re-point only nodes that are not `IN_FLIGHT` — a dispatched cycle is holding a copy of the header it was given, and changing its parent underneath it produces a conflicting write on return. Leave those at the root and re-point them once they land. If the map is already carrying named branches that no node represents, those branch names are the parents you are missing.

Every decomposition must explain how its pieces contribute to the parent. Distinguish a sufficient argument from a collection of useful probes, and state the remaining gaps, shared assumptions, and interactions that separate tests would miss.

A leaf is often the best next task, but a parent becomes `READY` as soon as enough results exist for useful integration — it need not wait for every child. Completing all children does not resolve the parent: make the connecting argument explicitly. Two mechanisms that both predict an observation have not been distinguished by it; integration may require a new discriminator, a combined model, or an honest statement that the question is underdetermined.

When comparing explanations, ask what observations differ between them, what would disprove the preferred one, and which alternative is missing. If this spans branches, keep `hypotheses.md` as a short index linking to authoritative nodes, with the decisive evidence for and against each. Record why a hypothesis is rejected or revived. Avoid unsupported numerical confidence.

## 7. When results change

A summary must retain the finding, its basis, its scope, and its consequence. "W was first recorded after X; earlier observations are sparse" must not become "W began after X."

Increment a node's revision when its result, material assumptions, or evidential basis change — not for spelling or progress notes. Keep a short note of substantive corrections.

For every substantive result update: before editing, write a pending entry in `map.md` naming the source node, the intended change, and the propagation still to do, and save the source result before touching its consumers. Then find consumers by searching for `Depends on`, flag the materially affected ones `NEEDS_REVIEW`, and carry that flag downstream, including into the map, the hypothesis index, and any synthesis. Check the `IN_FLIGHT` nodes too: a dispatched cycle is a consumer pinned to a snapshot you cannot flag, so record in the pending entry which leases were outstanding when the result changed, and reconcile each against the new revision as it returns rather than accepting its pins unchecked. Update the parent with a qualified summary, continuing upward only where the conclusion materially changes. Queue the rest for review rather than solving every branch at once. Refresh the map and log, then clear the pending entry.

During review, check the changed premise against the argument, then either repair the result or explain why it still holds, update the pinned revision, and restore the status. Pin the revision you relied on in every dependency, for arguments exactly as for numbers. The pin does not decide whether a conclusion survives; it records that the premise has moved since the conclusion was last checked, which is the piece of bookkeeping that still works when propagation is interrupted or a flag is missed.

Checkpoint after meaningful operations, not only at session end. Pending entries make interrupted multi-file updates recoverable; they do not substitute for saving the work.

## 8. The map

Keep these compact sections in `map.md`: the **current picture** — provisional answer and the major uncertainty, linked to supporting nodes, rewritten every cycle; **main branches** with status, finished ones collapsed; **ready work** as node ID, next operation, and why it matters; **waiting, blocked, and under review** with the reason for each; **pending updates**; and **budget** — cycles used, remaining, and when the last structural review happened.

After roughly ten cycles, or sooner when work stalls or a major premise fails, review the compressed picture: what has actually changed in the answer, whether the decomposition is still the right one, what alternative or interaction is missing, and which branch should stop. Retire branches rather than leaving them to rot in the queue. Record the decision briefly and adjust the queue. Read deeper only to resolve a specific concern.

## 9. Synthesis

Start from the question, the map, and the top-level results. Inspect supporting detail where it matters; do not reread every descendant.

In `synthesis.md`, give the direct answer, the few arguments carrying it, the supporting node revisions, the material limitations, and the most valuable remaining question. Distinguish established findings from provisional interpretations, and exclude invalidated conclusions or mark them clearly as awaiting review.

An adequate outcome may be a corrected premise, a narrower question, several surviving explanations, or a justified statement that the evidence cannot decide. Stop when the agreed question is sufficiently answered — not when every branch has been explored.

## 10. Failure modes

Things this protocol is specifically meant to prevent, which you will do anyway unless you watch for them:

Building the graph instead of answering the question — decomposing because decomposing is easy and always looks legitimate. Treating a written summary as an established result. Reading widely to be thorough, which costs context and buys little. Recording an inconclusive attempt as `RESOLVED` without saying it was inconclusive, or redefining the success condition downward until the evidence you have clears it. Agreeing with the current picture in the map rather than testing it. Asserting something from your own prior knowledge without marking it as such. And leaving a vague next operation, which quietly transfers the whole cost of the investigation to the next agent.
