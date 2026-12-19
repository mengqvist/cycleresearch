# Long Division for Thinking — Agent Protocol

Make difficult thinking local, persistent, and interruptible. Files hold the state. Each work item carries enough context that an agent with no memory of this investigation can perform one useful operation and leave the investigation better than it found it.

You have no memory of previous cycles. Everything you need is in the files, and everything the next agent needs must be written down before you stop. Two failure modes dominate: reading too much, which dilutes your context and hides the fact that nodes are not self-sufficient; and producing structure instead of findings, which feels like progress and is not.

Unlike arithmetic, research has no guaranteed decomposition. Treat the structure as a working model that can change. The objective is a justified answer, not a large reasoning graph.

## 1. Context discipline

For a routine cycle, read exactly: `question.md`, `map.md`, the selected node, and the files its **Required context** names. `node show ID` prints all of these, together with the node's state and standing. Nothing else.

Three usual starting points beyond that:

- **Integrating children:** start from the children's `## Result` sections rather than their whole files.
- **Moving through the tree:** `node related ID` lists a node's parent, children, premises, consumers, and the challenges and conflicts involving it. Use it to find neighbours instead of opening node files to look.
- **Structural review:** read `map.md`, `log.md`, the latest entry in `reviews.md`, and the `## Result` sections of top-level nodes.

The governing rule: start with the named context and the existing summaries, and read beyond them only to resolve a specific gap, contradiction, or verification need. Record the reason in the node's work section and repair the node's context afterward, so the next agent inherits the fix rather than the problem. Rereading an original source is frequently the right operation — when a summary has dropped a qualification, misread the evidence, or come into conflict with a sibling result, go back to the source instead of reasoning around it. What this section rules out is reading broadly for reassurance, not reading deliberately for a reason you can state.

If you needed a file the node did not name, add it to **Required context** and copy the missing premise into **Task and local context** before continuing. Treat a cycle that needs more than about five files, or that keeps expanding unplanned, as a prompt to check whether the node is too large or too vaguely specified — not as a rule compelling a split. A comparison across six short sources can be a perfectly well-formed task.

## 2. Files

Keep the investigation under `reasoning/`:

```text
question.md     Root question, scope, success condition
map.md          Current picture, work queue, pending updates
nodes/N001.md   Bounded questions, tests, calculations, integration tasks, challenges, conflicts
log.md          Compact audit trail; read at structural review
reviews.md      Structural review records, newest last
graph.md        Generated dependency graph for the owner; not read by agents
tools/node      The only writer of node files and of synthesis.md
tools/tree.py   Computes each node's state and standing and writes the tree in map.md; node runs it
.handoff/       Claims, archived revisions and the tool's records; never edit by hand
evidence/       Sources, code, outputs; link them from the nodes that rest on them
hypotheses.md   Optional index of competing explanations
synthesis.md    The answer, written with node synthesize
```

Keep `question.md` and `map.md` short — the map should stay under a page, with finished branches collapsed to one line each. Nodes are the only place detail accumulates. Use stable IDs and relative Markdown links. Create further structure only when actual work requires it.

`log.md` is the chronological diary, written by the tool. Each finished cycle adds one entry from your `--summary`, at most 40 words: action, result, implication. The tool starts the entry with the node and its revision, such as `N024@2:`, so leave them out. It ends the entry with the state changes the finish caused elsewhere, such as `→ N013 NEEDS_REVIEW`. The finding lives in the node; the log is the index to it.

## 3. The question

In `question.md`, record the original question and current formulation; scope, material definitions, assumptions, and relevant baseline; and the success condition, meaning what a satisfactory answer must establish. The investigation budget is 500 cycles. It is set here, not in `question.md`.

Clarify enough to begin useful work. Create the smallest useful decomposition and one executable node. Do not design the whole investigation in advance.

When the question changes, preserve the previous formulation and say why it changed. The synthesis then shows as needing review. Reassess top-level branches for relevance. Retire obsolete branches with `node set`, and reopen any finished result the change affects. The success condition is itself provisional: revisit it at structural review, because for most real questions you cannot know at the outset what would settle them. Record any substantive change to it in `question.md` with its justification, alongside the version it replaces. The bar may move because you understand the question better; it may never move because the evidence you happen to have is close to clearing a lower one.

## 4. The work cycle

A cycle is one bounded attempt, including an inconclusive one or a decomposition. All count toward the budget. A session may run several cycles; the discipline below is per cycle, not per session.

**Recover.** Finish any pending updates listed in the map before using the conclusions they affect.

**Select.** Prefer consequential progress relative to cost, including work that enables a later decisive test. That covers testing a consequential assumption, distinguishing between live explanations, unblocking an integration, checking a result the answer now leans on, and completing an intermediate step a decisive test depends on. Cheapness alone is not the criterion — and neither is a branch being tidy, data being accessible, or a node having sat in the queue a long time. If nothing on the queue bears on the answer even indirectly, say so in the map and either propose new work or move to synthesis.

**Check.** Read the node and its required context. `node show` gives the state and standing of the node and of each premise; do not build on a premise that is not settled without saying so.

**Work.** Perform the next operation. Answer, test, decompose, challenge a result, or change representation as useful. Preserve decisive evidence and reproducible calculations in `evidence/`, including the command that produced them, and link them from the node. Keep consequential failed tests. Distinguish four kinds of claim, and preserve that distinction across cycles: source-backed findings, deductions drawn from them, provisional assumptions, and unverified recollection. A finding verified in an earlier cycle stays usable on its recorded provenance and needs no rereading — recency is not what makes a claim reliable. But the next agent cannot reconstruct which kind a sentence is if you do not say so when you write it.

**Record.** Write the result in your draft, including how it could be wrong. Update the **Current picture** in `map.md` when the answer or its major uncertainty has changed. After recording the result, check whether it changes which operation deserves the next cycle. If it does, update **Next up** and say what made that operation worth doing now. Every log line states its implication for the root question, and "none yet — this supplies the input N016 needs" is a legitimate implication. A run of cycles whose implication lines say nothing at all is the signal that the work has gone into structure rather than findings. Last, submit with `node finish`, passing that line as `--summary`.

**Hand off.** Write the next operation now, while you still hold the context; this is the single highest-value thing you do in a cycle, and it is worthless if left until you are running out of room. The bar: an agent who reads only this node and the files it names must be able to execute it without guessing. "Continue investigating X" fails the bar. Name the action, the output it should produce, and the condition under which the agent should stop and escalate instead.

**Keep going.** The owner is usually not present, so ending a turn is not a pause — it is the investigation stopping with budget and work left, and nobody will notice until much later. Do not stop to report progress, summarise, or ask whether to continue. Stop only when the success condition is met, the budget is exhausted, the owner's instructions say to pause, or every remaining task is blocked. A decision that belongs to the owner blocks only the work that depends on it: record it under **Owner decisions** in the map and carry on with anything it does not touch. While claimed work is outstanding, work another ready node rather than waiting for it.

**Through the tool.** `reasoning/tools/node` is the only thing that writes node files. You write prose — the body of a node, in a draft — and the tool writes titles and headers, checks the whole tree, and updates the map's Tree block, the graph and the log. Never edit a file in `nodes/` or `.handoff/` directly; the tool notices, and refuses further changes until the edit is undone. Every cycle on a node goes through the tool, whether you work alone, beside other sessions or with subagents; another session may start at any time without your knowing. When the tool refuses something, its message says why and what to do: fix your draft or the situation, never the files. The [tool guide](reasoning/tools/README.md) has every option.

- `node show ID` — the context packet: question, map, the node, its state and standing, and its required context.
- `node related ID` — the node's neighbours. With `--foundations`, everything its result rests on.
- `node claim ID --owner NAME` — reserve a node before working on it or dispatching it; prints a token. NAME is `claude-` if you are Claude Code or `codex-` if you are Codex, followed by a few random characters, such as `claude-k3q9vz`. Give each subagent its own.
- `node finish ID --claim TOKEN --draft FILE --summary LINE` — submit the node. The draft is the node's body, from `## Task and local context` down, as for `node new`, or just the Result text. `--outcome` gives your judgement (section 5; default `DONE`), and `--depends` declares the results the node uses.
- `node finish ID --claim TOKEN --review REASON --summary LINE` — record that a result still stands after its premises or evidence changed (section 7).
- `node new --parent ID --title TITLE --draft FILE --depends IDS` — create a node from a body draft; prints its ID. Add `--claim NAME` to claim it in the same step, so no other session can take it first; it then prints the ID and the token. `--challenges ID` and `--conflicts IDS` create a challenge or a conflict (section 6).
- `node set ID --outcome BLOCKED|OPEN|RETIRED --reason TEXT` or `--parent ID` — block, unblock, retire or move an unclaimed node.
- `node refresh ID --claim TOKEN` — take in changes to the node's premises that landed during your claim. `node release ID --claim TOKEN --reason TEXT` — give a claim up without recording work.
- `node synthesize --draft FILE` — write `synthesis.md` (section 9).
- `node restore` — if the tool reports a node edited outside it, puts back the tool's version and saves the edited file under `.handoff/outside/`, so you can resubmit its text properly.

## 5. Nodes and the tree

Each node file has a header, written by the tool, and a body, written by you. Keep bodies brief and omit optional sections that do not help.

```markdown
# N014 — Determine whether W preceded X   <- title and header: written by the tool
Outcome: DONE
Revision: 2
Parent: N008
Depends on: N004
Checked: N004@3, N015@1       <- what this result was checked against, at its last finish
Evidence: evidence/dates.csv (3f2a9c1e0b7d)
Cycles: 14, 15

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
Findings, arguments, source locations, links to code and outputs in evidence/.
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

The tree has two kinds of link. `Parent` organises the work: a node's children are the nodes whose parent it is, and top-level nodes hang from the root question. `Depends on` lists the results the node actually uses. A node's **premises** are those results plus its children, because a parent's result integrates its children. Moving up — to the parent and the premises — gives context; moving down — to the children and the consumers — shows what a result supports and what a change would affect. You decide the links: the parent and premises go to `node new`, a changed parent to `node set`, changed premises to `--depends`. Never use circular support; the tool refuses it.

A file you had to read is not automatically a logical dependency. Declare a premise when you adopt a result. The tool records which revision of each premise your result was checked against, and when a premise later changes, your result shows as needing review. An undeclared premise is unprotected.

**The outcome is your judgement**, and you give it when you finish:

| Outcome | Meaning |
| --- | --- |
| OPEN | Work remains; the next operation says what. A provisional result may be recorded. |
| DONE | The bounded task is settled on its premises and evidence. An inconclusive or negative answer is still a finding if the Result says so. |
| ASSUMED | A working hypothesis or assumption adopted as true for now. Results resting on it are conditional on it. |
| BLOCKED | Waiting for a stated outside input; the body says what would unblock it. |
| RETIRED | No longer worth pursuing; record why, and any revival condition. |

**The state is computed** from the records every time, never written down. The map, `node show` and `node related` show it:

| State | Meaning |
| --- | --- |
| READY | An open node whose next operation can be performed now. |
| WAITING | An open node whose `Depends on` names a result that does not exist yet or is not settled. |
| IN_FLIGHT | Claimed by an agent. Do not select it. Its consumers are unaffected until it is finished. |
| HELD | A finished result resting on something not yet settled. Nothing to do until that settles. |
| NEEDS_REVIEW | A finished result whose premise or evidence changed since it was checked, or that a challenge or conflict found wrong. |
| RESOLVED | A finished result whose checks are all current. |
| BLOCKED, RETIRED | As recorded. |

A result is **settled** when it is DONE or ASSUMED and RESOLVED. Neither outcome nor state is confidence or truth; those belong in the result. **Standing** reports what a result rests on: *established*, *conditional on* assumptions, *contested by* unresolved conflicts, or *provisional* while something beneath it is unsettled. Let the standing of your premises inform how strongly you state a finding.

A claimed node stays IN_FLIGHT until its claimant finishes or releases it. At structural review, take over any claim whose owner is gone — the map warns about old claims and the warning says how — then either work the node or release it with a note of the abandoned attempt. An orphaned claim is otherwise invisible, and the node will sit unworked for the rest of the investigation.

## 6. Decompose, integrate, dispute

Create a child when the work is roughly one cycle's worth, independently executable, or reusable. Keep smaller steps inline. Before splitting, search for an existing node that already covers it. Create children with `node new`. A node that is genuinely self-sufficient can be dispatched to a parallel agent; that is the practical test of whether its local context is complete. Claim it before dispatching it.

Watch the shape of the tree as well as its content. When three or more nodes address the same sub-question, create a new parent named for that sub-question with `node new`, rather than promoting one of the nodes, and move them under it with `node set --parent`, so that the integration argument has somewhere to live; a flat tree of nodes all parented to the root defers every integration to a single step at synthesis, which is where it is hardest to do well and easiest to fake. If the map is already carrying named branches that no node represents, those branch names are the parents you are missing.

Every decomposition must explain how its pieces contribute to the parent. Distinguish a sufficient argument from a collection of useful probes, and state the remaining gaps, shared assumptions, and interactions that separate tests would miss. After decomposing, finish the parent `OPEN` with the children its next operation needs in `Depends on`; it waits for exactly those, so it need not wait for every child.

A parent's result integrates all of its children, so it can be finished DONE only when every child is settled; retire a child the answer no longer needs rather than leaving it hanging. Completing the children does not resolve the parent: make the connecting argument explicitly. Two mechanisms that both predict an observation have not been distinguished by it; integration may require a new discriminator, a combined model, or an honest statement that the question is underdetermined. A branch that cannot be settled with the evidence available is finished DONE with that inconclusive result and the condition that would settle it, so its parent can still integrate it; use BLOCKED only for work that will resume when an input arrives.

Depend on the node that summarises what you need, not on its deep leaves. A change deep in the tree then reaches you only if the summary itself changes, because the summary's review stops it otherwise.

Work that checks or extends a finished result, such as a replication or an extension, goes beside it with the result in `--depends`, not under it: a child contributes to its parent's result.

**Hypotheses.** When comparing explanations, ask what observations differ between them, what would disprove the preferred one, and which alternative is missing. Record a hypothesis you are adopting in order to proceed as its own node finished `ASSUMED`, and depend on it; everything built on it is then shown as conditional on it, all the way to the synthesis. If this spans branches, keep `hypotheses.md` as a short index linking to authoritative nodes, with the decisive evidence for and against each. Record why a hypothesis is rejected or revived. Avoid unsupported numerical confidence.

**Challenges.** To dispute a finished result — an audit, a counterexample, a flaw in its reasoning — create a node with `node new --challenges ID`. Finish it DONE with `--verdict UPHELD` if the result fails, or `--verdict REJECTED` if it survives. An upheld verdict sends that revision of the result to review, and everything resting on it waits; a review cannot overrule it, so the result's author revises it or challenges the challenge. A rejected challenge is kept as scrutiny the result has withstood. A challenge never rests on what it disputes.

**Conflicts.** When results disagree and the record cannot yet say which holds, do not suppress either: create a node with `node new --conflicts 'ID, ID'`, and if it cannot be settled now, `--outcome BLOCKED` with the observation or test that would settle it in its body. Work continues. Everything resting on the disagreeing results is shown as contested until the conflict is resolved, including the synthesis. When it can be settled, finish it DONE with `--verdict` naming the results found wrong, which then go to review, or `RECONCILED` if both hold once properly scoped.

## 7. When results change

A summary must retain the finding, its basis, its scope, and its consequence. "W was first recorded after X; earlier observations are sparse" must not become "W began after X."

Revision 1 is a node's first recorded result. The revision advances when that result, its material assumptions, or its evidential basis change — not for spelling or progress notes. `node finish` applies it; use `--material` or `--editorial` when the default would be wrong. Keep a short note of substantive corrections.

When a result is revised, everything that rests on it is shown as needing review or held behind it; the finish reports which, and the log keeps it. Those reviews are ordinary work: queue them rather than solving every branch at once. In the same cycle, bring the map's current picture and `hypotheses.md` in line wherever they cite the changed result. If you cannot finish that, list what remains under **Pending updates** in the map.

To review a node, claim it and check the changed premise or evidence against the argument. If the finding, assumptions, and evidential basis still hold, finish with `--review` and the reason; the result keeps its revision, and everything held behind it is released without further work. Otherwise submit a revised result, which sends the review on to its own consumers. Revise only when the result really changed: an unnecessary revision costs every consumer a review. If a premise changed while you held the claim, the finish refuses; read the change, run `node refresh`, and finish again.

To send a result to review yourself — when the question changes or you find a flaw — challenge it (section 6), or reopen it with `node claim --reopen` and revise it.

Checkpoint after meaningful operations, not only at session end: save evidence as you go and keep your draft current, so an interrupted cycle can resume from them.

## 8. The map

The map holds the present state of the investigation and nothing else: the past belongs in the log and `reviews.md`, detail belongs in nodes. It has six sections, and the whole map should stay near a page:

- **Current picture** — the provisional answer and its major uncertainty, linked to supporting nodes, in a couple of hundred words. Updated when the answer or its uncertainty changes.
- **Tree** — the block between the `tree:begin` and `tree:end` markers, written by the tools whenever a node changes. It shows the synthesis line, each node's computed state, the work queue, unresolved conflicts and open challenges. Never edit it.
- **Next up** — at most five lines, each a node ID and why it matters now. The order and the reason are judgement; which nodes are ready is not, and the Tree block already says it.
- **Owner decisions** — open questions only the owner can settle, each with the work it blocks.
- **Pending updates** — follow-up edits to the map or hypothesis index that a changed result still requires. Delete an entry once it is done.
- **Budget** — one plain line, not a list item, starting with the number: `N of B cycles used; last structural review: cycle R`, where B is the budget from section 3 and R is 0 until the first review. The tool keeps the count N and redraws it on every change; you update R after a structural review.

Hand-written sections refer to nodes by ID but **never restate a state, revision or standing**. The tools compute those; a copy written by hand will eventually disagree with them.

At cycles 10, 20, and every 10 cycles thereafter, or sooner when work stalls or a major premise fails, review the compressed picture: what has actually changed in the answer, whether the decomposition is still the right one, what alternative or interaction is missing, which conflicts and challenges remain open, and which branch should stop. Looking back over these cycles, was a better next operation already available when another was chosen? If so, record what made it easy to miss. Retire branches with `node set` rather than leaving them to rot in the queue. Append the review to `reviews.md`, keep only its decisions in the map, and adjust the queue. Read deeper only to resolve a specific concern.

## 9. Synthesis

The agent responsible for the overall answer performs closeout when the root success condition is met, the investigation budget is exhausted, or all useful work is blocked. Start from the question, the map and the top-level Results; inspect supporting detail where it matters, without rereading every descendant. `node related ID --foundations` on each top-level result lists what it rests on, with the assumptions and contested results marked: those are the limitations the synthesis must state. Clear the map's **Pending updates**, and at a budget or blocker stop identify what remains open. Do this before reporting the outcome to the owner.

Write the synthesis as a draft and submit it with `node synthesize --draft FILE`. The tool records which revisions it covers and shows its state and standing at the top of the map. It refuses while a top-level result is unsettled; write a provisional synthesis with `--provisional` only when closing out at a budget or blocker stop, and say in it what is unsettled. When a covered result changes or the question is edited, the synthesis shows as needing review; revise it then.

In the synthesis, give the direct answer, the few arguments carrying it, the supporting nodes, the assumptions it is conditional on and the conflicts that contest it, the other material limitations, and the most valuable remaining question. Distinguish established findings from provisional interpretations, and exclude invalidated conclusions or mark them clearly as awaiting review.

An individual worker finishes its assigned node and hands it back. At an owner-requested pause or session limit, leave the map and next operation ready for resumption; write a synthesis then only if a closeout condition is also met or the owner asked for one.

An adequate outcome may be a corrected premise, a narrower question, several surviving explanations, or a justified statement that the evidence cannot decide. Stop when the agreed question is sufficiently answered — not when every branch has been explored.

## 10. Failure modes

Things this protocol is specifically meant to prevent, which you will do anyway unless you watch for them:

Building the graph instead of answering the question — decomposing because decomposing is easy and always looks legitimate. Treating a written summary as an established result. Reading widely to be thorough, which costs context and buys little. Recording an inconclusive attempt as DONE without saying it was inconclusive, or redefining the success condition downward until the evidence you have clears it. Recording a working hypothesis as DONE instead of ASSUMED. Resolving a disagreement by quietly preferring one result instead of recording the conflict. Revising a result that a review would have kept, which sends needless work downstream. Agreeing with the current picture in the map rather than testing it. Asserting something from your own prior knowledge without marking it as such. And leaving a vague next operation, which quietly transfers the whole cost of the investigation to the next agent.
