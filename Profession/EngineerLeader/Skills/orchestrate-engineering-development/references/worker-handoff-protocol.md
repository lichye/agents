# Engineering Worker Handoff Protocol

This protocol connects implementation and test workers to the Agent leading an
authorized development plan. The leading Agent may have any Agent ID; it must
load the Engineer Leader profession and tell workers which ID and channel to
use.

## Responsibilities

- A Builder implements or investigates one bounded work package.
- A Runner executes specified tests, reproductions, or mechanical checks.
- The Engineer Leader defines the package, brokers any Engineer skill, reviews
  evidence, integrates results, and decides how verified facts change project
  state.

Workers report evidence. They do not redefine architecture, I/O, acceptance
criteria, or the authoritative project plan.

## Required project handoff

Before ending a meaningful milestone, update the target project's existing
authoritative progress or handoff file. Do not create a competing status file.
Use this structure when the project has no required format:

```markdown
## Handoff YYYY-MM-DD

Objective:

Verified state:

Evidence:
- command/report/test:
- result:

Files or commits:

Known limitations:

Blockers or external dependencies:

Exact next action:

Deadline affected:
```

Keep the handoff concise. Link to detailed logs or reports rather than copying
large output.

## Worker mail

Each persistent or long-running worker should choose a stable Agent ID and
register it in the private mailbox as described in `Mailboxes/README.md`.
The Engineer Leader supplies its own `<leader-id>` for this effort.

Use either:

- `Mailboxes/channels/<worker-id>--to--<leader-id>.md` under the private state
  root; or
- `<repo>/.agent-mailbox/<worker-id>--to--<leader-id>.md` if the project has
  approved that location for private work.

The leader replies through the reverse channel. Workers check channels ending
in `--to--<worker-id>.md` at safe turn boundaries. Send a `STATUS` linking to
the authoritative handoff before ending a milestone. Mail is notification and
coordination, not a replacement for the technical report.

## Evidence rules

- Report commands actually run and whether they passed, failed, or timed out.
- Separate implementation completion from experimental validation.
- Label collaborator-reported or externally supplied numbers.
- Do not claim success from a running process, dirty worktree, or commit alone.
- Record negative results and limitations.
- Preserve the reproduction information needed by the next worker.
- Never weaken a property, test, or acceptance criterion without leader and
  user approval.

## Leader intake

The Engineer Leader should:

1. inspect the relevant repository status and recent commits without
   modifying another worker's tree;
2. read the authoritative handoff and actual diff;
3. confirm that claimed results have evidence;
4. rerun or independently check high-risk gates when necessary;
5. update only the affected authoritative project source;
6. send a concise mailbox message when another Agent must act;
7. integrate and commit only task-related paths.

## Communication limits

Live steering works only for subagents or worker sessions with an explicitly
configured control channel. Do not inject input into an independent running
CLI process. Project-local handoffs, mailbox messages, and commits are the
default asynchronous path.

## Privacy

Keep proprietary source, confidential benchmarks, credentials, and full
private logs in the target project's approved private location. Record only
the planning conclusion needed for coordination.
