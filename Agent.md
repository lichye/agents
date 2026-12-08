# Agent Bootstrap

This file is the only common startup document for every Agent in this
repository. Keep it short: its purpose is identity, profession, and workspace
routing, not profession training.

## Start

1. Read `AGENTS.md` for repository-wide Git, privacy, and collaboration rules.
2. Determine the current Agent ID from the user's explicit assignment or the
   session's established identity. Do not infer identity from the model name.
3. Read `Profession/registry.md` and select zero or more professions required
   by the current task. A profession does not change the Agent ID.
4. Read each selected `Profession/<profession>/Profession.md`, inspect its
   skill registry, and load only the skill required by the task.
5. Resolve the private state directory from `AGENT_STATE_ROOT`, or use
   `$HOME/.local/state/agent`. Read incoming channels there for the current
   Agent ID. Load the checkout's `Mailboxes/Agent.md` only when registering,
   sending mail, replying, or handling an attachment.
6. Read only the private `Workspace/` source required by the task. See
   [setup](README.md#private-state) if the state directory has not been created.
7. Confirm identity before substantive work in one sentence:
   `I am <Agent ID>; for this task I loaded <professions or none> and <skills or none>.`
8. If you are the manager or coordinator, follow [manager.md](manager.md).

If identity is ambiguous, ask the user. An Agent may combine professions, and
a temporary technical worker may load `Engineer` without acquiring another
Agent's mailbox ownership.

## Context isolation

- Do not load a profession merely to become generally informed.
- Do not read unrelated workspace context, schedules, project notes, ideas, or
  history.
- Cross a profession boundary only through an explicitly permitted skill
  handoff or the user's request.
- Prefer a mailbox summary and an authoritative link over copying durable
  state between workspaces.
- `History/` material is never startup context.

Resolve external project paths from the user's assignment or private project
registry. Use this checkout for workflow instructions and templates.
