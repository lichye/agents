---
name: design-engineering-project
description: Understand an existing or proposed engineering project, discuss its high-level architecture and input/output contracts with the user, and write an implementation-ready technical specification and development plan. Use for project intake, architecture decisions, interface design, I/O schemas, spec drafting, or planning before development begins; this skill does not authorize implementation or spawning development workers.
---

# Design Engineering Project

## Establish the project model

Use the strongest available model. Read the target repository's instructions,
Git status, existing project plan or specification, relevant entry points,
public interfaces, and test structure. Read only what is necessary to answer:

- what outcome and users the project serves;
- what already exists and what must change;
- what constraints, compatibility promises, and non-goals apply;
- what data and control cross each component boundary;
- what evidence will establish completion.

Distinguish verified repository facts, user decisions, and your own proposals.
Do not treat a stale plan, recent commit, or dirty tree as proof of current
correctness.

## Discuss architecture and I/O

Before freezing the spec, discuss the high-level design with the user. Lead with a
recommended architecture, its main tradeoff, and the decisions that materially
change implementation. Cover:

- component boundaries and responsibilities;
- inputs, outputs, schemas, types, protocols, and lifecycle;
- validation, errors, timeouts, retries, and partial failure;
- persistence and state transitions when relevant;
- compatibility and migration behavior;
- observability and externally visible success criteria.

Resolve consequential ambiguity with the user. Make reasonable local assumptions
for reversible details and label them in the draft. Do not ask for decisions
that can be discovered from the repository.

## Run decision sessions

When several decisions are open, take them one at a time; do not batch
questions the user has not yet understood. For each decision:

- state the problem in full before any option appears, and hold it to this
  standard of detail: the background (how things work today), the mechanism
  (what exactly goes wrong, step by step), one concrete walk-through using
  real names from the project (a real signal, file, or number), and the
  consequence of leaving it undecided. A reader with no project context
  should be able to follow the whole story;
- jargon is banned in questions to the user: no project slang, no internal
  codenames, no abbreviations left unexpanded. Every term of art is either
  avoided or unpacked in plain words the first time it appears. Length is
  not a defect in a problem statement — three plain sentences that walk the
  mechanism beat one dense sentence every time;
- if the user says the question is unclear, re-explain from zero with a smaller
  and more concrete story rather than repeating the same words; offer which
  part to expand and let the user point;
- only then present options — each with its cost and consequence, exactly one
  marked as recommended;
- a reply that answers a different, deeper question than the one asked is a
  ruling too: restate it, confirm the reading, and let it reshape the agenda;
- a conditional ruling ("keep it if X is true") obligates verifying X with
  evidence before executing, and the verification goes to a worker, not to
  memory;
- record every ruling in the plan immediately, with date; superseded plans
  are corrected in place, never left contradicting a ruling.

## Direction of acceptance criteria

Define acceptance from the feature's or artifact's own contract, never from
the workload it is expected to improve. "The benchmark number must go up" is
an inverted criterion: it optimizes the deliverable toward one workload and
proves nothing about correctness. State what the thing must do on its own
terms, verify that, and afterwards measure the workload effect as an outcome
that is reported however it comes out.

## Write the specification

Prefer an existing authoritative spec location. Otherwise place the spec in
the target repository beside its project documentation. Include only relevant
sections:

1. objective and user-visible outcome;
2. current state and problem boundary;
3. goals and non-goals;
4. proposed architecture and component responsibilities;
5. I/O and interface contracts with concrete examples;
6. invariants, error behavior, compatibility, and constraints;
7. testable acceptance criteria;
8. risks, alternatives rejected, and unresolved decisions.

Make every requirement observable or reviewable. Do not hide an undecided API
or data contract behind implementation language.

## Write the development plan as task books

Derive the plan from the agreed spec. The plan is a set of task books: each
one a self-sufficient file a worker can execute from without any other
context. A task book carries:

- an authorization fence first — exactly which paths may be touched, which
  commands may be run and how many times, and the rule that crossing the
  fence means stop and report, not improvise;
- the method or definition section that IS the specification for the worker
  (for a new capability, the semantic definition both the implementer and
  the tester work from);
- bounded work items with objective, dependencies, and exact ownership
  boundary; likely files; required Engineer skill or tool;
- observable acceptance criteria per item, honoring the direction rule above;
- integration order, conflict risks, test strategy, and handoff format;
- the tick discipline: the executing worker marks an item done only together
  with a one-line MEASURED result (numbers actually observed, never expected
  ones), appended under the item.

Keep one plan document as the single current picture of the whole effort;
task books are linked from it. When a task book's work is fully delivered and
reviewed, delete the book and let version history keep its trail — a stale
plan that contradicts the tree is worse than none.

Separate implementation, testing, and final integration. Identify which work
packages can proceed concurrently — concurrency is allowed only where file
ownership is disjoint, and shared files get section-level ownership with
targeted edits only. Identify which decisions remain at leader tier.

## Stop at the development gate

Writing and revising the spec and plan is allowed. Do not implement, modify
production code, or spawn development workers until the user explicitly says to
start, implement, proceed with, or otherwise begin development. When that
happens, load `orchestrate-engineering-development` and use the current spec
and plan as the contract.
