# Long Division for Thinking — Agent Protocol

Make difficult thinking local, persistent, and interruptible. Files hold the state. Each work item carries enough context that an agent with no memory of this investigation can perform one useful operation and leave the investigation better than it found it.

You have no memory of previous cycles. Everything you need is in the files, and everything the next agent needs must be written down before you stop. Two failure modes dominate: reading too much, which dilutes your context and hides the fact that nodes are not self-sufficient; and producing structure instead of findings, which feels like progress and is not.

Unlike arithmetic, research has no guaranteed decomposition. Treat the structure as a working model that can change. The objective is a justified answer, not a large reasoning graph.

## 1. Context discipline

For a routine cycle, read exactly: `question.md`, `map.md`, the selected node, and the files its **Required context** names. `node show ID` prints all of these, with the node's state and standing. Nothing else.

Four usual starting points beyond that:

- **Integrating children:** start from the children's `## Result` sections rather than their whole files.
- **Moving through the tree:** `node related ID` lists a node's neighbours; use it instead of opening files to look.
- **Finding what was already done or said:** `node search WORDS` ranks passages across nodes, findings, the log, the map and evidence, and any source folders the owner has listed, showing each node's state. Put an exact phrase in double quotes, and narrow with `--only findings,nodes,log,notes,evidence,sources`. Search before reading files to look for something, and open only what it points to.
- **The larger picture** — weighing conflicting evidence, structural review, synthesis: start from `node known`, which lists every finding by topic with what it rests on, then `map.md`, `log.md` and the latest entry in `reviews.md`. Use `node search` to gather every passage bearing on the point in dispute, across branches and rounds of work.

The governing rule: start with the named context and the existing summaries, and read beyond them only to resolve a specific gap, contradiction, or verification need. Record the reason in the node's work section and repair the node's context afterward, so the next agent inherits the fix rather than the problem. Rereading an original source is frequently the right operation — when a summary has dropped a qualification, misread the evidence, or come into conflict with a sibling result, go back to the source instead of reasoning around it. What this section rules out is reading broadly for reassurance, not reading deliberately for a reason you can state.

If you needed a file the node did not name, add it to **Required context** and copy the missing premise into **Task and local context** before continuing. Treat a cycle that needs more than about five files, or that keeps expanding unplanned, as a prompt to check whether the node is too large or too vaguely specified — not as a rule compelling a split. A comparison across six short sources can be a perfectly well-formed task.

## 2. Files

Keep the investigation under `reasoning/`:

```text
question.md     Root question, scope, success condition
map.md          Current picture, work queue, pending updates
nodes/N001.md   Work nodes, conflicts, and findings
log.md          Compact audit trail, written by the tool
reviews.md      Structural review records, newest last
evidence/       Sources, code, outputs; link them from the nodes that rest on them
search-paths.txt  Optional: folders of source text outside reasoning/ that node search covers
synthesis.md    The answer, written with node synthesize
graph.md        Generated dependency graph for the owner; not read by agents
tools/          The node tool, the only writer of node files, and tree.py
.handoff/       The tool's records; never edit by hand
```

Keep `question.md` short. Detail accumulates in nodes, knowledge in findings. Use stable IDs and relative Markdown links. `log.md` gets one entry per finished cycle from your `--summary` of at most 40 words — action, result, implication — and its job is to show when the work has gone round in circles.

## 3. The question

In `question.md`, record the original question and current formulation; scope, material definitions, assumptions, and relevant baseline; and the success condition, meaning what a satisfactory answer must establish. The budget is the second number in the map's **Budget** line, 500 unless the owner sets another; the tool counts cycles against it.

Clarify enough to begin useful work. Create the smallest useful decomposition and one executable node. Do not design the whole investigation in advance.

When the question changes, preserve the previous formulation and say why. Reassess top-level branches, retire obsolete ones with `node set`, and reopen finished results the change affects. The success condition is itself provisional: revisit it at structural review, because for most real questions you cannot know at the outset what would settle them. Record any substantive change to it with its justification, alongside the version it replaces. The bar may move because you understand the question better; it may never move because the evidence you happen to have is close to clearing a lower one.

When the success condition is met and the synthesis is written, the investigation is closed. Follow-on work — a release, a paper, a data harvest, a new question the answer raised — starts a new investigation with its own `question.md`, linking back to this one and depending on its findings by citation. Do not keep extending a closed question with new versions.

## 4. The work cycle

A cycle is one bounded attempt, including an inconclusive one or a decomposition. Each `node finish` counts one toward the budget. A session may run several cycles; the discipline below is per cycle, not per session.

**Recover.** Finish any pending updates listed in the map before using the conclusions they affect.

**Select.** Prefer consequential progress relative to cost, including work that enables a later decisive test. That covers testing a consequential assumption, distinguishing between live explanations, settling a conflict, unblocking an integration, checking a result the answer now leans on, and completing an intermediate step a decisive test depends on. Cheapness alone is not the criterion — and neither is a branch being tidy, data being accessible, or a node having sat in the queue a long time. If nothing on the queue bears on the answer even indirectly, say so in the map and either propose new work or move to synthesis.

**Check.** Read the node and its required context. `node show` gives the state and standing of the node and of each premise; do not build on a premise that is not settled without saying so.

**Work.** Perform the next operation. Answer, test, decompose, dispute a result, or change representation as useful. Preserve decisive evidence and reproducible calculations in `evidence/`, including the command that produced them, and link them from the node. Keep consequential failed tests. Distinguish four kinds of claim, and preserve that distinction across cycles: source-backed findings, deductions drawn from them, provisional assumptions, and unverified recollection. A finding verified in an earlier cycle stays usable on its recorded provenance and needs no rereading — recency is not what makes a claim reliable. But the next agent cannot reconstruct which kind a sentence is if you do not say so when you write it.

**Record.** Write the result in your draft, including how it could be wrong, and submit it with `node finish`, passing the log line as `--summary`. Every log line states its implication for the root question; "none yet — this supplies the input N016 needs" is a legitimate implication, but a run of lines that say nothing is the signal that the work has gone into structure rather than findings. If the result establishes something the answer will use, record it as a finding or add it to an existing one (section 7). Update the map's **Current picture** when the answer or its major uncertainty has changed.

**Hand off.** Write the next operation now, while you still hold the context; this is the single highest-value thing you do in a cycle, and it is worthless if left until you are running out of room. The bar: an agent who reads only this node and the files it names must be able to execute it without guessing. "Continue investigating X" fails the bar. Name the action, the output it should produce, and the condition under which the agent should stop and escalate instead.

**Keep going.** When the owner is not present, ending a turn is not a pause — it is the investigation stopping with budget and work left. Do not stop to report progress or ask whether to continue. Stop only when the success condition is met, the budget is exhausted, the owner's instructions say to pause, or every remaining task is blocked. A decision that belongs to the owner blocks only the work that depends on it: record it under **Owner decisions** in the map and carry on with anything it does not touch.

**Through the tool.** `reasoning/tools/node` is the only writer of node files, alone or beside other sessions and subagents. You write prose in a draft; the tool writes headers, checks the tree, and updates the map's Tree block, the graph and the log. Never edit `nodes/` or `.handoff/` directly; the tool notices and refuses further changes until `node restore` undoes the edit. When it refuses something, its message says why and what to do. The usual cycle is `node show`, `node claim ID --owner NAME` (NAME is `claude-` or `codex-` and a few random characters, one per agent), then `node finish ID --claim TOKEN --draft FILE --summary LINE`, with `--outcome` for your judgement; if you stop without finishing, give the claim up with `node release ID --claim TOKEN --reason TEXT`. The other commands appear where they are needed below; the [tool guide](reasoning/tools/README.md) has every option.

## 5. Nodes and the tree

Each node file has a header, written by the tool, and a body, written by you. Keep bodies brief and omit optional sections that do not help.

```markdown
# N014 — Determine whether W preceded X   <- title and header: written by the tool
Outcome: DONE
Revision: 2
Parent: N008
Depends on: N004
Checked: N004@3, N015@1       <- the revisions this result was checked against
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
```

`Parent` organises the work. `Depends on` lists the results the node actually uses — a file you had to read is not automatically a logical dependency. A node's **premises** are those results plus its children, because a parent's result integrates its children. Declare a premise when you adopt a result: the tool records the revision your result was checked against, and when the premise later changes, your result shows as needing review. An undeclared premise is unprotected. The tool refuses circular support.

**The outcome is your judgement**, given when you finish:

| Outcome | Meaning |
| --- | --- |
| OPEN | Work remains; the next operation says what. A provisional result may be recorded. |
| DONE | The bounded task is settled on its premises and evidence. An inconclusive or negative answer is still a finding if the Result says so. |
| ASSUMED | A working hypothesis adopted as true for now. Everything resting on it is shown as conditional on it. |
| BLOCKED | Waiting for a stated outside input; the body says what would unblock it. |
| RETIRED | No longer worth pursuing; record why, and any revival condition. |

**The state is computed** from the records every time, never written down. The map, `node show` and `node related` show it:

| State | Meaning |
| --- | --- |
| READY | An open node whose next operation can be performed now. |
| WAITING | Waiting on a named result that is not yet settled. Nothing to do here until it is. |
| NEEDS_REVIEW | A finished result whose premise or evidence changed since it was checked, or that a dispute found wrong. |
| RESOLVED | A finished result whose checks are all current. |
| IN_FLIGHT | Claimed by an agent. Do not select it. |
| BLOCKED, RETIRED | As recorded. |

A result is **settled** when it is DONE or ASSUMED and RESOLVED. Neither outcome nor state is confidence or truth; those belong in the result. Each result also has a **standing**: *conditional on* the assumptions beneath it, *contested by* unresolved conflicts touching it, *provisional* while something beneath it is unsettled, or *established*. Let it inform how strongly you state a finding.

## 6. Decompose, integrate, dispute

Create a child when the work is roughly one cycle's worth, independently executable, or reusable. Keep smaller steps inline. Before creating a node, run `node search` on its subject for work that already covers it; `node new` also names existing nodes with much the same title. A node that is genuinely self-sufficient can be dispatched to a parallel agent; that is the practical test of whether its local context is complete. Claim it before dispatching it.

Create nodes with `node new --parent ID --title TITLE --draft FILE`, adding `--depends` for the results a node uses and `--claim NAME` to claim it at once. When three or more nodes address the same sub-question, create a parent named for it and move them under it with `node set --parent`, so the integration argument has somewhere to live; a flat tree defers every integration to the synthesis, where it is hardest to do well and easiest to fake. Every decomposition must explain how its pieces contribute to the parent, distinguishing a sufficient argument from a collection of probes. After decomposing, finish the parent `OPEN` with the children its next operation needs in `--depends`.

A parent's result integrates all of its children, so it can be finished DONE only when every child is settled; retire a child the answer no longer needs. Completing the children does not resolve the parent: make the connecting argument explicitly. Two mechanisms that both predict an observation have not been distinguished by it. A branch that cannot be settled with the evidence available is finished DONE with that inconclusive result and the condition that would settle it; use BLOCKED only for work that will resume when an input arrives. Work that checks or extends a finished result goes beside it, with the result in `--depends`, not under it.

**Hypotheses.** When comparing explanations, ask what observations differ between them, what would disprove the preferred one, and which alternative is missing. Record a hypothesis you adopt in order to proceed as a node or finding finished `ASSUMED`, and depend on it, so that everything built on it is shown as conditional on it. Record why a hypothesis is rejected or revived. Avoid unsupported numerical confidence.

**Disputes and conflicts.** When a result looks wrong — an audit, a counterexample, a flaw in its reasoning — or two results disagree, do not quietly prefer one: create a conflict with `node new --conflicts IDS`, naming the result or results in question. Everything resting on them is shown as contested until it is settled, including the synthesis. If it cannot be settled now, make it `--outcome BLOCKED` with the observation or test that would settle it in its body, and carry on with other work. When it is settled, finish it DONE with `--wrong` naming the results found wrong, or `--wrong none` if they all stand once properly scoped. A result found wrong needs review, and a review cannot overrule the verdict: revise the result, or dispute the conflict in turn. A result that survives keeps the conflict on record as scrutiny it has withstood.

## 7. Findings: what is known

Nodes hold the work; findings hold what it established. A finding is a short node with no parent, grouped by topic, stating one thing the answer can rely on and resting on the settled results that support it. Three hundred resolved nodes are not knowledge; a few dozen findings, each with its support, scope and standing, are.

- **Record one** when a result establishes something the answer, a later decision or another branch will use. First run `node search --only findings` on its subject: if a finding already says it, add support instead. To record it: `node new --finding --topic TOPIC --title STATEMENT --depends IDS --draft FILE`. The title is the statement in one line. The draft starts at `## Result` and gives Finding, Basis, Scope and limitations, and Could be wrong if. Reuse an existing topic where one fits; the tool lists them when you name a new one.
- **Add support** when another settled result bears out an existing finding: `node support F --by N062 --note TEXT`. That keeps the statement and its revision, so nothing resting on it needs review. When a result instead contradicts a finding, record a conflict over the two.
- **Revise or retire** a finding when its statement, scope or basis changes: claim it with `--reopen` and finish it with the new Result, which sends whatever rests on it to review; retire it with `node set` when it no longer holds.
- **Depend on findings.** A node that uses established knowledge depends on the finding, not the leaves beneath it; a change deep in the tree then reaches it only if the finding itself changes.

The same observation recurring across rounds of work is one finding with growing support, not a new line in the map each time. `node known` ends with the settled results no finding rests on; at structural review, either attach those that matter or leave them as the intermediate steps they were.

## 8. When results change

A summary must retain the finding, its basis, its scope, and its consequence. "W was first recorded after X; earlier observations are sparse" must not become "W began after X."

The revision advances when a result, its material assumptions, or its evidential basis change — not for spelling or progress notes. `node finish` applies it; use `--material` or `--editorial` when the default would be wrong. When a result is revised, everything resting on it shows as needing review or waiting behind it; the finish reports which, and the log keeps it. Queue those reviews rather than solving every branch at once, and in the same cycle bring the Current picture in line wherever it cites the changed result, or list what remains under **Pending updates**.

To review a node, claim it and check the changed premise or evidence against the argument. If the finding, assumptions and evidential basis still hold, finish with `--review` and the reason; the result keeps its revision and everything waiting behind it is released without further work. Otherwise submit a revised result. Revise only when the result really changed: an unnecessary revision costs every consumer a review. If a premise changes while you hold the claim, the finish refuses; read the change, run `node refresh`, and finish again. To rework a settled result yourself, claim it with `--reopen`.

Checkpoint after meaningful operations, not only at session end: save evidence as you go and keep your draft current.

## 9. The map

The map holds the present state of the investigation; the past belongs in the log and `reviews.md`, detail in nodes, knowledge in findings. Its sections:

- **Current picture** — the present answer, described in full: the provisional answer, the arguments carrying it, the major uncertainties and live conflicts, and what would change it. Cite findings and nodes by ID rather than restating their detail. Rewrite it when the answer changes; never append history to it. The tool warns past 1,000 words.
- **Current references** [if any] — what results are judged against now, such as the model version or baseline in force, each with the node that set it. Replace entries; do not append.
- **Tree** — generated between the `tree:begin` and `tree:end` markers: the synthesis line, the findings count, the work tree and the work queue. Never edit it.
- **Next up** — at most five node IDs, each with why it matters now.
- **Owner decisions** — open questions only the owner can settle, each with the work it blocks.
- **Pending updates** — follow-up edits a changed result still requires; delete each once done.
- **Budget** — one plain line: `N of B cycles used; last structural review: cycle R`. The tool keeps N; you update R.

Hand-written sections never restate a state, revision or standing; a copy will eventually disagree with the tools.

At cycles 10, 20, and every 10 thereafter, or sooner when work stalls or a major premise fails, hold a structural review. Start from `node known`: what has changed in the answer, which findings are missing or should be merged, which conflicts remain open and what would settle them, whether the decomposition still fits, what alternative is missing, and which branch should stop. Was a better next operation available when another was chosen? Record what made it easy to miss. Take over claims whose owner is gone (the map's warning says how), retire branches rather than leaving them to rot, append the review to `reviews.md`, and rewrite the Current picture if it has drifted into history.

## 10. Synthesis

Perform closeout when the success condition is met, the budget is exhausted, or all useful work is blocked. Clear the map's **Pending updates**, then start from the question, the map and `node known --full`, inspecting supporting detail only where it matters. `node related ID --foundations` lists what a finding or result rests on, with assumptions and contested results marked: limitations the synthesis must state.

Submit the synthesis with `node synthesize --draft FILE`. The tool records the top-level results and findings it covers and refuses while one is unsettled; use `--provisional` only at a budget or blocker stop, and say what is unsettled. When a covered result or the question changes, the synthesis shows as needing review.

In the synthesis, give the direct answer, the few arguments carrying it, the findings and nodes supporting it, the assumptions it is conditional on and the conflicts that contest it, the other material limitations, and the most valuable remaining question. Distinguish established findings from provisional interpretations, and exclude invalidated conclusions or mark them clearly as awaiting review.

An adequate outcome may be a corrected premise, a narrower question, several surviving explanations, or a justified statement that the evidence cannot decide. Stop when the agreed question is sufficiently answered — not when every branch has been explored.

## 11. Failure modes

Things this protocol is specifically meant to prevent, which you will do anyway unless you watch for them:

Building the graph instead of answering the question — decomposing because decomposing is easy and always looks legitimate. Treating a written summary as an established result. Reading widely to be thorough, which costs context and buys little. Recording an inconclusive attempt as DONE without saying it was inconclusive, or redefining the success condition downward until the evidence you have clears it. Recording a working hypothesis as DONE instead of ASSUMED. Resolving a disagreement by quietly preferring one result instead of recording the conflict. Letting knowledge pile up in node Results and map history instead of consolidating it into findings. Revising a result that a review would have kept, which sends needless work downstream. Agreeing with the current picture in the map rather than testing it. Asserting something from your own prior knowledge without marking it as such. And leaving a vague next operation, which quietly transfers the whole cost of the investigation to the next agent.
