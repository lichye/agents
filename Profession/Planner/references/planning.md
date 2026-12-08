# Document planning guide

## Classify new information

Classify a user update as a deadline, appointment, project status, task, idea,
blocker, completed item, or reference. Identify the owning source before
editing it.

Distinguish:

- hard deadline: externally imposed;
- internal target: chosen buffer or collaboration milestone;
- tentative date: expected but unconfirmed;
- reminder: action date rather than completion deadline.

Check conflicts with travel, teaching, reviews, and submissions. Separate
today's actions from longer-term background and update durable state only when
the user supplied a real change.

## Plan capacity

- Deadline-bound submissions outrank undated engineering.
- Request collaborator-dependent work early and track it as waiting.
- Keep completed projects visible in history, not in daily lists.
- Give new ideas bounded exploration until they earn a milestone.
- Treat tool engineering separately from a research-paper submission.
- Use the designated engineering project index or a mailbox status when
  technical sequencing matters; do not reconstruct experiment state independently.

## Maintain durable state

Resolve the following paths from the private state root described in
`Workspace/README.md`.

- A date or appointment changes `Workspace/Planning/Schedule/`.
- An immediate planning fact belongs in `Workspace/Planning/Context/`.
- A personal or administrative action changes one file under
  `Workspace/Planning/Admin/`.
- A technical result belongs in its project source or
  `Workspace/Engineering/`; request a concise schedule implication if needed.
- A durable research idea or claim belongs in `Workspace/Research/`.

Avoid copying the same changing fact into several files. Preserve completed
records by moving concise summaries to history rather than deleting them.

## Manage the paper library

Use the paper library location supplied by the user. Keep its Git operations
separate when it has its own repository.

1. Read its `AGENTS.md` and inspect its status.
2. For requested intake, verify title, authors, venue, and year; canonically
   rename the PDF; place the required matching copies; update group records
   only when requested or materially relevant; and remove the processed intake
   copy.
3. Preserve dirty or untracked work under authored-paper directories.
4. Stage and commit only the requested organization or manuscript paths.
5. Synchronize the paper library independently when authorized.

## Finish a planning session

Ensure the newest explicit user statement is reflected, remove completed work
from active lists, preserve waiting triggers, inspect changed and staged paths,
and report the focused commit plus remaining action.
