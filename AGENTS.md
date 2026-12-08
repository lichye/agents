# Repository Instructions

## Scope

These rules apply to the whole repository. It provides a portable workflow
for coordinating agents.

Every Agent starts with `Agent.md`, resolves its stable Agent ID, and loads
zero or more task-relevant professions through `Profession/registry.md`.
Professions are composable capabilities, not identities or owners of durable
state.

## Global boundaries

- `Profession/`: reusable profession guides, skill registries, skills, and
  method references.
- `Workspace/`: templates for planning, research, and engineering.
- `Mailboxes/`: registration template and communication protocol.
- `Agent.md`: minimal identity, profession, and workspace router.
- `AGENTS.md`: only repository-wide rules.

Keep live workspace and mailbox records outside this checkout, in
`${AGENT_STATE_ROOT:-$HOME/.local/state/agent}`. References to live
`Workspace/` and `Mailboxes/` paths are relative to that private directory.
Follow the owning repository's rules for external project artifacts.

Do not recreate a global default context, schedule, portfolio, skill registry,
or project folder at the repository root. Put reusable methods under their
profession and durable facts under the authoritative workspace.

## Capability and workspace isolation

1. Load only the professions and skills required by the current task.
2. Loading a profession grants a method, not ownership of a workspace or
   another Agent's files.
3. Read only the task-relevant workspace source. Do not scan schedules,
   projects, ideas, or history merely to become generally informed.
4. A profession may broker a skill from another profession only when its guide
   explicitly allows it. Read the other profession's registry and selected
   skill, not its whole directory.
5. When a fact affects a workspace outside the current edit scope, send a
   concise mailbox message with the authoritative path and requested action.
6. Mail is coordination, not durable truth. Apply a confirmed fact to its
   authoritative workspace or owning project.
7. User statements and authoritative project reports outrank older notes.
8. A running process, dirty tree, or recent commit proves activity, not a
   correct or complete result.

An explicit user request may temporarily broaden profession or workspace
access. Keep the edit and context scope limited to that request and leave a
handoff when another Agent must continue the work.

## Multi-Agent Git protocol

Several Agents may update this repository. Preserve each other's work.

1. Before editing, inspect `git status --short --branch`.
2. Pull from `origin` when the worktree can be synchronized safely. Prefer
   `git pull --rebase`; never hide unknown work with autostash.
3. Inspect recent commits and re-read shared files immediately before editing.
4. Partition work by profession, workspace, and file wherever possible.
5. Never revert, overwrite, stash, clean, or stage changes of unknown origin.
6. Stage only task-related paths and inspect the staged diff.
7. When authorized to commit and push, create one focused commit and pull
   with rebase before pushing.
8. Never rewrite shared history or force-push.

If a pull, rebase, or push conflicts, preserve both sides. Report the
conflicting paths and ask the user or the owning Agent.

## Mailboxes

Each private channel under `Mailboxes/channels/` has one writer: the Agent
ID before `--to--`. Recipients reply through a reverse channel and never edit
the sender's channel. Each Agent may add or update only its own registry row.

At startup, read incoming channels for the current Agent ID. Read
`Mailboxes/Agent.md` only when performing a mailbox operation that needs the
full protocol. Keep large data and sensitive source material outside mail;
small reports and tables are acceptable attachments.

## Privacy

Commit only reusable workflow material and synthetic examples here. Use
placeholders for credentials, account IDs, local paths, hosts, and private
project names. Keep personal records, confidential reviews, proprietary
source, and private communication in approved private storage. Record only
the facts needed for the task.
