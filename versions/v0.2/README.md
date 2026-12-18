# Long Division for Thinking

> **Archived workflow (v0.2).** For new investigations, use the [current workflow](../current/README.md).
> This version ships `CLAUDE.md` for Claude Code and `AGENTS.md` for Codex; they hold the same protocol.

A protocol for running a long investigation across many short agent sessions.

The premise comes from long division. You can multiply two large numbers you could never
hold in your head, because the method breaks the problem into steps that are each
locally obvious, and the paper holds the state between them. Three properties make that
work: state is external, the next operation is obvious without reconstructing everything
above it, and the whole thing is interruptible. This workflow applies the same idea to
research questions, with files as the paper and agents as the arithmetic.

What long division also has, and research does not, is a guaranteed decomposition and a
cheap check — you can multiply back. Most of the protocol's weight sits on substitutes
for those two things: every result must state how it could be wrong, and the structure
is treated as a working model that gets revised when it turns out to be wrong.

## When this is worth the overhead

Use it for a question that will take dozens of hours, has several partly independent
sub-questions, and where you can tell whether an answer is right by some means other
than its own plausibility — a benchmark, a reference implementation, a dataset that
disagrees with you. The verification requirement is the important one. Without it, a
fluent and entirely mistaken investigation is indistinguishable from a successful one,
and the protocol will produce the mistaken one with excellent bookkeeping.

It is a poor fit for a question that turns on a single insight rather than accumulated
steps, and for anything one good session would answer. For those, decomposition mostly
documents being stuck in more detail.

## Layout

```text
CLAUDE.md               The protocol for Claude Code. The agent reads this every session.
AGENTS.md               The same protocol for Codex.
reasoning/
  question.md           Root question, scope, success condition, budget
  map.md                Current picture, main branches, ready work, budget
  nodes/N001.md         One bounded question, test, or integration task each
  log.md                One line per cycle with the action, result, and implication
  evidence/             Sources, scripts, derived data, outputs
  hypotheses.md         Optional index of competing explanations
  synthesis.md          Written at the end, not maintained during the work
```

## Getting started

Everything you do is before the first cycle. Budget an hour or so, most of it on
`question.md`.

**1. Check the fit.** See the section above. If there is no way to tell a right answer
from a plausible one, stop here.

**2. Put the files in place.** Copy `CLAUDE.md` (Claude Code), `AGENTS.md` (Codex), or both
to the root of the repository the work happens in. Create `reasoning/nodes/` and
`reasoning/evidence/`. The agent creates everything else as it goes.

**3. Get your baseline numbers.** You need roughly where things stand before you can set
a target. Approximate is fine — the first node reproduces the baseline exactly and
supersedes whatever you wrote, which is itself a useful check: if it cannot reproduce
your numbers, that is a finding before any real work starts.

**4. Write `question.md` yourself.** Skeleton below, with what each part is for in the
next section. Do not delegate this and do not have the agent draft it.

**5. Decide the budget and the kill criterion.** How many cycles, and roughly how many
cycles of no movement means the question was wrong rather than the protocol. Write the
first down in `question.md`; keep the second in your head, but decide it now, because it
is much harder to judge once you are invested.

**6. Start it**, with the kickoff prompt below, and then leave it alone until the budget
runs out or something lands that you want to see.

### question.md skeleton

```markdown
# Root question

**v1.** <the question, framed around how the problem misbehaves>

<why that pattern is itself evidence, and what it rules out as a valid test>

## Scope
In scope: <the parts of the system under investigation>
Out of scope unless a node shows a conclusion depends on it: <the rest>

## Oracles
<each source of truth; which is the target and which the instrument;
 and that a node must say which it tested against, and report conflicts
 rather than splitting the difference>

## Baseline
<the current numbers, per dataset or component>

## Success condition
1. Everything improves or holds; no regression; evaluated simultaneously.
2. Per-component targets: <numbers you chose>
3. The structure in the residuals is gone, not just the average.
4. Parameters defensible, or their departure documented.

<what a legitimate negative result would look like>
<changes to this condition go in this file with their justification>

## Treat as open
<prior conclusions, with why each is suspect>

## Constraints to hold fixed
<domain facts not to re-derive or quietly violate>

## Levers
<the variables that separate one candidate fault from another, and what each isolates>
<when a change improves one lever and degrades another, that pair is the
 compensating pair: record it rather than choosing between them>

## Method constraints
<known cost sinks; e.g. first node builds a normalised extract and everything
 afterwards reads that>

## Budget
<N cycles, structural review roughly every 10 cycles>

## First node
**N001 — <title>.** <concrete done-when>
```

### Kickoff prompt

```
Read the project instructions and reasoning/question.md. Read reasoning/map.md if it exists, or start the map.
Create N001 as question.md describes if it does not exist, then begin cycling.
Work continuously until the budget is exhausted or the success condition is met.
```

Keep it this short. Anything that needs saying belongs in the project instructions
(`CLAUDE.md` or `AGENTS.md`), where every future session will see it — a kickoff prompt is read once and then lost. Do not approve
a plan before the agent starts: the protocol's selection rule is better than a plan made
before any evidence exists.

## Writing question.md

This is the part worth spending an hour on, and the part to write yourself. The
formulation, the scope and the success condition determine almost everything downstream,
and an agent asked to draft them will produce something agreeable rather than something
sharp. Everything after this, the agent can do.

**Frame the root question around the symptom pattern, not the symptom.** "Why is the
model inaccurate" is not a question. "Why do local fixes trade error between datasets
rather than reducing it" is, because the trade-off behaviour is itself evidence — in
that case, evidence that some fitted parameter is absorbing a structural error
elsewhere. Whatever is strange about how the problem misbehaves usually belongs in the
first paragraph.

**Say what is in scope and what is not**, and allow the boundary to be crossed by a node
that demonstrates it needs to be. Scope that cannot be revised just gets ignored later.

**Name the oracles separately.** Most investigations have more than one source of truth —
a reference implementation and a set of measurements, say, or a spec and a production
system. They are different things and they will eventually conflict. Say which one is
the target and which is the instrument, and say that a node must state which it is
testing against. Where they conflict, the right instruction is to report the conflict,
not to split the difference.

**Record the baseline** before anything changes, exactly, with the numbers.

**Write a success condition that compensation cannot satisfy.** Quantitative targets per
dataset, no regression anywhere, evaluated simultaneously rather than one at a time, and
a requirement that the structure in the residuals be gone rather than merely the average
being acceptable. Add a clause that parameters must sit in defensible ranges or have
their departure documented. Then say that changes to the condition go in the file with
their justification: the bar may move because the question is better understood, never
because the current evidence is close to clearing a lower one. Set the numbers yourself —
a number you chose is much harder for an agent to argue down later.

**Define what a legitimate negative result looks like.** "We established that the
reference uses an unrecoverable constant, characterised it, and documented an empirical
fit with its scope stated" is an answer. Say so explicitly, or the agent will keep
tuning.

**List what to treat as open.** Prior conclusions, especially ones derived from a single
test case, with the reason each is suspect. This is where you pre-empt the agent
inheriting a mistake.

**List the physical or domain constraints to hold fixed**, so they are not re-derived or
quietly violated.

**Give it levers.** The most valuable section in practice. Name the variables that
separate one candidate fault from another: for each candidate, an input or condition you
can vary that exercises that part of the system and leaves the others largely unchanged.
Tuning against an aggregate metric defeats itself; tuning against orthogonal levers does
not. Say that when a change improves one lever and degrades
another, that pair is the compensating pair and should be recorded rather than chosen
between.

**Add method constraints that are known cost sinks.** If the data needs parsing, say the
first node builds a normalised extract and everything afterwards reads that.

**Set a budget**, and name the first node with a concrete done-when.

## Running it

A cycle is one bounded attempt: pick the node, read only what it names, do the operation,
record the result with how it could be wrong, propagate, write the next operation while
the context is still in hand. Several cycles run per session. Nodes that are genuinely
self-sufficient can be dispatched in parallel; a dispatched node is marked `IN_FLIGHT`
with a lease in its own header, because a claim recorded only in the map will not stop
another agent from picking the same node up.

The agent maintains `map.md` by hand. It records the current answer, the main branches,
which nodes are ready or blocked, pending updates, and the remaining budget. When a
finding changes, the agent checks the nodes that cite its revision and flags affected
conclusions for review.

## Your job while it runs

Four things the agent should not decide. Setting the success condition and its numbers.
Approving a change of scope, since those are really decisions about what you are trying
to build. Resolving a conflict between two oracles, where the question is which one you
actually care about. And calling the kill criterion: agree in advance roughly how many
cycles of empty implication lines and an unmoved current picture means the *question* was
wrong rather than the protocol, because from inside the files those two look identical.

Between runs, the things worth reading are the current picture and main branches in
`map.md`, along with the last few entries in `log.md`. Healthy looks like:
implication lines that say something about the root question, nodes retired on evidence
with revival conditions recorded, and results that name what would overturn them.
Unhealthy looks like a growing tree with an unmoved answer, implication lines that
restate the action, and branches accumulating in the queue rather than being retired.
