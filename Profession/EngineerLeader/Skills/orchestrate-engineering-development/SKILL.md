---
name: orchestrate-engineering-development
description: Lead implementation of an approved engineering spec and plan after the user explicitly authorizes development. Use when the user says to start development, implement, proceed with a plan, or organize a development team; form tiered subagents, broker matching Engineer skills, partition work, supervise implementation and testing, review evidence, and integrate the result.
---

# Orchestrate Engineering Development

## Verify the gate and contract

Proceed only after explicit development authorization. Read the current spec,
plan, target repository instructions, Git status, relevant handoff, and recent
changes. Resolve any open decision that would change architecture, I/O, data
compatibility, or acceptance criteria before delegating dependent work.

Keep the strongest available model as leader. The leader owns architecture,
scope, work partitioning, acceptance, conflict resolution, integration, and
the final evidence judgment.

## Form the team

Turn the plan into independently reviewable work packages. For each worker,
state:

- one concrete objective and its dependencies;
- exact files or components it may edit;
- protected files and explicit non-goals;
- interface and I/O contract it must preserve;
- observable acceptance criteria;
- required checks and final report format.

Partition files whenever possible. Do not give several workers overlapping
ownership without an explicit integration sequence.

Use Builder-tier models for bounded implementation and technical investigation.
Use Runner-tier models for test execution, reproduction, log collection, and
mechanical checks. Choose from available models and record meaningful
substitutions for any project-specific assignment.

Pin every worker's model explicitly at spawn. Inheritance follows whatever
model the leader session happens to be running, which changes mid-session;
relying on it has silently launched workers on the wrong (and most expensive)
tier. An unpinned spawn is a defect even when it happens to land right.

Give each worker a run budget when execution costs matter: the exact commands
it may run and how many times. A worker that exhausts its budget without
meeting the bar records the state honestly and stops — it never re-runs
quietly, and a measurement whose artifacts were overwritten before archiving
is restated as unreproducible rather than re-earned without authorization.

## Broker Engineer skills

Inspect `Profession/Engineer/Skills/registry.md` for each work package. Load
only a matching Engineer skill and its task-relevant references, then provide
the worker with the exact skill path and scope. If no skill matches, give a
self-contained work package rather than loading unrelated skills.

Do not use skill brokerage to scan `Workspace/Engineering/`. Workspace access
still requires an exact project-state need.

## Supervise development

Spawn independent workers in parallel within available concurrency. Keep
useful leader work moving while they run: review interfaces, prepare
integration, inspect risks, or clarify acceptance evidence.

Require workers to report:

- files changed and decisions made;
- commands actually run;
- PASS, FAIL, TIMEOUT, or UNKNOWN for every check;
- limitations, blockers, and unverified assumptions;
- exact next action when incomplete.

Steer or correct workers when they leave scope, weaken acceptance criteria,
conflict with the spec, or claim results without evidence. Do not accept a
commit or running process as proof of completion.

## Separate implementation and testing

Assign routine execution to Runner-tier workers after the relevant code is
ready. Give them the required environment, exact commands, expected artifacts,
and result classification. A failed or unknown result returns to a bounded
Builder work package; the runner does not redesign the system or silently
change the test.

For a NEW capability, run implementation and testing back to back: two
Builder-tier workers in parallel from the same written definition in the task
book, and that definition is the only specification either may use. The
implementer writes no tests and never reads the tester's output; the tester
never reads the implementer's working tree (existing APIs are read from the
last committed state) and derives every expected answer by hand from the
definition, writing the derivation into the test itself. The reviewer runs
the tests against the implementation; a disagreement is settled against the
definition — expectations are never adjusted to match the code, and code is
never patched to match a test that misreads the definition.

Require all reports by attribution: what was verified, with the numbers
actually measured; what is blocked, by what external cause. A bare failure
count, an expected number written before measurement, or a tick without its
measured line is returned to the worker.

Anything escalated to the user — an open question, a finding, a queued ruling —
is written to the same standard as a decision session: background, mechanism,
one concrete walk-through with real names, consequence, in plain language
with every term of art unpacked. A compressed jargon line is not an
escalation; it is a note the leader still owes the translation of.

## Gate every delivery through independent acceptance review

Before integrating any delivery, spawn a dedicated review worker on the
strongest available model at maximum rigor, with
[acceptance-review-protocol.md](references/acceptance-review-protocol.md) as
its brief. The reviewer re-derives, recounts, and re-measures; the executor's
report is a list of claims to verify, never a source of facts. Its final line
is a COMMIT-READY yes/no, and nothing is committed or integrated before yes.

Reviewer findings split into substance defects (the deliverable is wrong) and
ledger defects (the record of it is wrong — miscounts, unreproducible
measurement rows, stale cross-references). Both block COMMIT-READY; ledger
corrections may be applied by the leader as bookkeeping, substance defects
return to a bounded work package.

## Integrate and close

Integrate in dependency order and preserve unrelated dirty work. Confirm that
the implementation matches the agreed architecture and I/O contract, all
acceptance criteria have evidence, documentation reflects the final behavior,
and known limitations are explicit. Commit in logical units with messages
that say what was verified, not only what was changed.

For long-lived or cross-session workers, read
[worker-handoff-protocol.md](references/worker-handoff-protocol.md) and use the
target project's authoritative handoff rather than inventing a second status
file.
