# Long Division for Thinking — Agent Protocol

Make difficult thinking local, persistent, and interruptible. Files hold the state. Each work item carries enough context that an agent with no memory of this investigation can perform one useful operation and leave the investigation better than it found it.

You have no memory of previous cycles. Everything you need is in the files, and everything the next agent needs must be written down before you stop. Two failure modes dominate: reading too much, which dilutes your context and hides the fact that nodes are not self-sufficient; and producing structure instead of findings, which feels like progress and is not.

Unlike arithmetic, research has no guaranteed decomposition. Treat the structure as a working model that can change. The objective is a justified answer, not a large reasoning graph.

## 1. Context discipline

For a routine cycle, read exactly: `question.md`, `map.md`, the selected node, and the files its **Required context** names. Nothing else.

Three usual starting points beyond that:

- **Integrating children:** start from the children's `## Result` sections rather than their whole files.
- **Moving through the tree:** `node related ID` lists a node's parent, children, premises and consumers, with their status and revision. Use it to find neighbours instead of opening node files to look.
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
tools/node      The only writer of node files; every change to a node goes through it
tools/tree.py   Validates the nodes and generates the tree in map.md; node runs it
.handoff/       Claim records and node history kept by tools/node; never edit by hand
evidence/       Sources, code, outputs
hypotheses.md   Optional index of competing explanations
synthesis.md    Written at the end, not maintained during the work
```

Keep `question.md` and `map.md` short — the map should stay under a page, with finished branches collapsed to one line each. Nodes are the only place detail accumulates. Use stable IDs and relative Markdown links. Create further structure only when actual work requires it.

`log.md` is the chronological diary, written by `node finish` from the `--summary` you give it. One entry per cycle, at most 40 words — action, result, implication — citing the node and revision (`N024@2`) rather than restating what the node already says. The finding lives in the node; the log is the index to it. An entry that needs more than 40 words is carrying detail that belongs in a node's Result.

## 3. The question

In `question.md`, record the original question and current formulation; scope, material definitions, assumptions, and relevant baseline; and the success condition, meaning what a satisfactory answer must establish. The investigation budget is 500 cycles. It is set here, not in `question.md`.

Clarify enough to begin useful work. Create the smallest useful decomposition and one executable node. Do not design the whole investigation in advance.

When the question changes, preserve the previous formulation and say why it changed. Reassess top-level branches for relevance, flag affected nodes `NEEDS_REVIEW` and retire obsolete branches explicitly, both with `node set`. The success condition is itself provisional: revisit it at structural review, because for most real questions you cannot know at the outset what would settle them. Record any substantive change to it in `question.md` with its justification, alongside the version it replaces. The bar may move because you understand the question better; it may never move because the evidence you happen to have is close to clearing a lower one.

## 4. The work cycle

A cycle is one bounded attempt, including an inconclusive one or a decomposition. All count toward the budget. A session may run several cycles; the discipline below is per cycle, not per session.

**Recover.** Finish any pending updates listed in the map before using the conclusions they affect.

**Select.** Prefer consequential progress relative to cost, including work that enables a later decisive test. That covers testing a consequential assumption, distinguishing between live explanations, unblocking an integration, checking a result the answer now leans on, and completing an intermediate step a decisive test depends on. Cheapness alone is not the criterion — and neither is a branch being tidy, data being accessible, or a node having sat in the queue a long time. If nothing on the queue bears on the answer even indirectly, say so in the map and either propose new work or move to synthesis.

**Check.** Read the node and its required context. Verify that the results it depends on are still valid and not under review. Do not build on a premise whose own dependencies are flagged.

**Work.** Perform the next operation. Answer, test, decompose, challenge an assumption, or change representation as useful. Preserve decisive evidence and reproducible calculations in `evidence/`, including the command that produced them. Keep consequential failed tests. Distinguish four kinds of claim, and preserve that distinction across cycles: source-backed findings, deductions drawn from them, provisional assumptions, and unverified recollection. A finding verified in an earlier cycle stays usable on its recorded provenance and needs no rereading — recency is not what makes a claim reliable. But the next agent cannot reconstruct which kind a sentence is if you do not say so when you write it.

**Record.** Write the result in your draft, including how it could be wrong. Update the **Current picture** in `map.md` when the answer or its major uncertainty has changed. After recording the result, check whether it changes which operation deserves the next cycle. If it does, update **Next up** and say what made that operation worth doing now. Every log line states its implication for the root question, and "none yet — this supplies the input N016 needs" is a legitimate implication. A run of cycles whose implication lines say nothing at all is the signal that the work has gone into structure rather than findings. Last, submit with `node finish`, passing that line as `--summary`.

**Hand off.** Write the next operation now, while you still hold the context; this is the single highest-value thing you do in a cycle, and it is worthless if left until you are running out of room. The bar: an agent who reads only this node and the files it names must be able to execute it without guessing. "Continue investigating X" fails the bar. Name the action, the output it should produce, and the condition under which the agent should stop and escalate instead.

At budget exhaustion, synthesise what is known rather than silently extending. If every useful task is blocked, state the missing input and synthesise provisionally.

**Keep going.** The owner is usually not present, so ending a turn is not a pause — it is the investigation stopping with budget and work left, and nobody will notice until much later. Do not stop to report progress, summarise, or ask whether to continue. Stop only when the success condition is met, the budget is exhausted, the owner's instructions say to pause, or every remaining task is blocked. A decision that belongs to the owner blocks only the work that depends on it: record it under **Owner decisions** in the map and carry on with anything it does not touch. While `IN_FLIGHT` work is outstanding, work another ready node rather than waiting for it.

**Through the tool.** `reasoning/tools/node` is the only thing that writes node files. You write prose — the body of a node, in a draft — and the tool writes titles and headers, checks the whole tree, and updates the map's Tree block, the graph and the log. Never edit a file in `nodes/` or `.handoff/` directly; the tool notices, and refuses further changes until the edit is undone. Every cycle on a node goes through the tool, whether you work alone, beside other sessions or with subagents; another session may start at any time without your knowing. If the tool refuses a change, it says why: fix your draft or the situation, never the files. Details and examples are in [the tool guide](reasoning/tools/README.md).

- `node show ID` — the context packet: question, map, the node and its required context.
- `node related ID` — the node's parent, children, premises and consumers.
- `node claim ID --owner NAME` — reserve a node before working on it or dispatching it; prints a token. NAME is `claude-` if you are Claude Code or `codex-` if you are Codex, followed by a few random characters, such as `claude-k3q9vz`. Give each subagent its own.
- `node finish ID --claim TOKEN --draft FILE --summary LINE` — submit the node. The draft is the node's body, from `## Task and local context` down, as for `node new`, or just the Result text. `--status` gives the outcome (default `RESOLVED`; `WAITING` after decomposing, `READY` or `BLOCKED` when stopping early). `--depends` declares changed premises. `--material` or `--editorial` overrides the tool's revision decision when it would be wrong. `--repin` handles a review that only updates pins (section 7), and `--reconciled` acknowledges premises that changed while you held the claim.
- `node new --parent ID --title TITLE --draft FILE --depends PINS` — create a node from a body draft; prints its ID. Add `--claim NAME` to claim it in the same step, so no other session can take it first; it then prints the ID and the token.
- `node set ID --status STATUS --reason TEXT` or `--parent ID` — flag an unclaimed node `NEEDS_REVIEW`, retire, block or wait it, make it `READY`, or move it to another parent. A review flag is carried to every node that depends on it.
- `node restore` — if the tool reports a node edited outside it, puts back the tool's version and saves the edited file under `.handoff/outside/`, so you can resubmit its text properly.

## 5. Nodes and the tree

Each node file has a header, written by the tool, and a body, written by you. Keep bodies brief and omit optional sections that do not help.

```markdown
# N014 — Determine whether W preceded X   <- title and header: written by the tool
Status: READY
Revision: 1
Parent: N008
Depends on: N004@2
Cycles: 14, 15          <- optional: cycles in which this node was worked
Lease: cycle 16         <- only while claimed

## Task and local context    <- body: yours, from here down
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

The tree has two kinds of link. `Parent` organises the work: a node's children are the nodes whose parent it is, and top-level nodes hang from the root question. `Depends on` lists the node results actually used as premises, each pinned to the revision relied on, and its reverse gives a node's consumers. Moving up — to the parent and the premises — gives context; moving down — to the children and the consumers — shows what a result supports and what a change would affect. Read the links with `node related` and the Tree block in the map. You decide the links and the tool records them: the parent and premises go to `node new`, a changed parent to `node set`, changed premises to `--depends`.

A file you had to read is not automatically a logical dependency. Declare a premise when you adopt a result, including a child result used by its parent, pinned to the revision you relied on. The tool uses these pins to flag your node when a premise changes, so an undeclared premise is unprotected. Never use a circular dependency as support.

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

A claimed node is `IN_FLIGHT` until its claimant finishes it. Before dispatching a node, check with `node related` that its premises are current. At structural review, check any node claimed more than five cycles ago. If its owner is gone, take it over with `node claim ID --owner NAME --reclaim GENERATION` (`node show` gives the owner and generation), then either work it or finish it with `--status READY` and a note of the abandoned attempt — an orphaned claim is otherwise invisible, and the node will sit unworked for the rest of the investigation.

## 6. Decompose, then integrate

Create a child when the work is roughly one cycle's worth, independently executable, or reusable. Keep smaller steps inline. Before splitting, search for an existing node that already covers it. Create children with `node new`. A node that is genuinely self-sufficient can be dispatched to a parallel agent; that is the practical test of whether its local context is complete. Claim it before dispatching it.

Watch the shape of the tree as well as its content. When three or more nodes address the same sub-question, create the parent with `node new` and move them under it with `node set --parent`, so that the integration argument has somewhere to live; a flat tree of nodes all parented to the root defers every integration to a single step at synthesis, which is where it is hardest to do well and easiest to fake. The tool will not move a claimed node; move those once they land. If the map is already carrying named branches that no node represents, those branch names are the parents you are missing.

Every decomposition must explain how its pieces contribute to the parent. Distinguish a sufficient argument from a collection of useful probes, and state the remaining gaps, shared assumptions, and interactions that separate tests would miss.

A leaf is often the best next task, but a parent becomes `READY` (`node set`) as soon as enough results exist for useful integration — it need not wait for every child. Completing all children does not resolve the parent: make the connecting argument explicitly. Two mechanisms that both predict an observation have not been distinguished by it; integration may require a new discriminator, a combined model, or an honest statement that the question is underdetermined.

When comparing explanations, ask what observations differ between them, what would disprove the preferred one, and which alternative is missing. If this spans branches, keep `hypotheses.md` as a short index linking to authoritative nodes, with the decisive evidence for and against each. Record why a hypothesis is rejected or revived. Avoid unsupported numerical confidence.

## 7. When results change

A summary must retain the finding, its basis, its scope, and its consequence. "W was first recorded after X; earlier observations are sparse" must not become "W began after X."

A node's revision advances when its result, material assumptions, or evidential basis change — not for spelling or progress notes. `node finish` applies it; use `--material` or `--editorial` when the default would be wrong. Keep a short note of substantive corrections.

When a finish changes a result materially, the tool archives the previous revision and flags every node that depends on it, directly or through others, `NEEDS_REVIEW`; agents holding claims on those nodes are told when they finish. Those reviews are ordinary work: queue them rather than solving every branch at once. In the same cycle, bring the map's current picture, `hypotheses.md` and `synthesis.md` in line wherever they cite the changed result. If you cannot finish that, list what remains under **Pending updates** in the map. To flag nodes yourself — when the question changes, or a review shows a premise is wrong — use `node set --status NEEDS_REVIEW`, which also flags everything downstream.

During review, check the changed premise against the argument. If the finding, assumptions, and evidential basis still hold, record why and update the pin at the same result revision with `node finish --repin` and the checked pins. Otherwise submit a material revision. Either way, the finish sets the node's status again. Pin the revision you relied on in every dependency, for arguments exactly as for numbers. The pin does not decide whether a conclusion survives; it records that the premise has moved since the conclusion was last checked, which is the piece of bookkeeping that still works when propagation is interrupted or a flag is missed.

Checkpoint after meaningful operations, not only at session end: save evidence as you go and keep your draft current, so an interrupted cycle can resume from them.

## 8. The map

The map holds the present state of the investigation and nothing else: the past belongs in the log and `reviews.md`, detail belongs in nodes. It has six sections, and the whole map should stay near a page:

- **Current picture** — the provisional answer and its major uncertainty, linked to supporting nodes, in a couple of hundred words. Updated when the answer or its uncertainty changes.
- **Tree** — the block between the `tree:begin` and `tree:end` markers, written by the tools whenever a node changes. Never edit it.
- **Next up** — at most five lines, each a node ID and why it matters now. The order and the reason are judgement; which nodes are ready is not, and the Tree block already says it.
- **Owner decisions** — open questions only the owner can settle, each with the work it blocks.
- **Pending updates** — follow-up edits to the map, hypothesis index or synthesis that a changed result still requires. Delete an entry once it is done.
- **Budget** — one plain line, not a list item, starting with the number: `N of B cycles used; last structural review: cycle R`, where B is the budget from section 3 and R is 0 until the first review. The tool keeps the count N and redraws it on every change; you update R after a structural review.

Hand-written sections refer to nodes by ID but **never restate a status or revision**. That rule is what keeps the map consistent: a status written in two places will eventually disagree with itself, and the node header is the one that is kept current.

At cycles 10, 20, and every 10 cycles thereafter, or sooner when work stalls or a major premise fails, review the compressed picture: what has actually changed in the answer, whether the decomposition is still the right one, what alternative or interaction is missing, and which branch should stop. Looking back over these cycles, was a better next operation already available when another was chosen? If so, record what made it easy to miss. Retire branches with `node set` rather than leaving them to rot in the queue. Append the review to `reviews.md`, keep only its decisions in the map, and adjust the queue. Read deeper only to resolve a specific concern.

## 9. Synthesis

The agent responsible for the overall answer performs closeout when the root success condition is met, the investigation budget is exhausted, or all useful work is blocked. After recording the final results and propagating material changes, read the synthesis against the current question and the top-level Results it relies on. Before reporting the outcome to the owner, create or revise the synthesis wherever its answer, cited revisions, or limitations are missing or stale. At a budget or blocker stop, identify what remains open. This check is part of the final handoff.

An individual worker finishes its assigned node and hands it back. At an owner-requested pause or session limit, leave the map and next operation ready for resumption. Produce a synthesis at that point if the investigation has also reached a closeout condition or the owner requested one.

Start from the question, the map, and the top-level results. Inspect supporting detail where it matters; do not reread every descendant.

In `synthesis.md`, give the direct answer, the few arguments carrying it, the supporting node revisions, the material limitations, and the most valuable remaining question. Distinguish established findings from provisional interpretations, and exclude invalidated conclusions or mark them clearly as awaiting review.

An adequate outcome may be a corrected premise, a narrower question, several surviving explanations, or a justified statement that the evidence cannot decide. Stop when the agreed question is sufficiently answered — not when every branch has been explored.

## 10. Failure modes

Things this protocol is specifically meant to prevent, which you will do anyway unless you watch for them:

Building the graph instead of answering the question — decomposing because decomposing is easy and always looks legitimate. Treating a written summary as an established result. Reading widely to be thorough, which costs context and buys little. Recording an inconclusive attempt as `RESOLVED` without saying it was inconclusive, or redefining the success condition downward until the evidence you have clears it. Agreeing with the current picture in the map rather than testing it. Asserting something from your own prior knowledge without marking it as such. And leaving a vague next operation, which quietly transfers the whole cost of the investigation to the next agent.
