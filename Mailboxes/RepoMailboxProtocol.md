# Repository-Local Mailboxes

A CLI worker and its assigned Engineer Leader may communicate directly inside
an authorized project checkout through:

```text
<repo>/.agent-mailbox/
```

Use the same channel naming and message format as the central private
mailboxes:

```text
<sender-id>--to--<recipient-id>.md
```

Examples:

```text
.agent-mailbox/example-worker--to--example-lead.md
.agent-mailbox/example-lead--to--example-worker.md
```

## Rules

1. Each channel has one writer: the Agent named before `--to--`.
2. A Worker reads channels whose filename ends in `--to--<worker-id>.md`.
3. The leader scans channels ending in `--to--<leader-id>.md`.
4. Replies go in the reverse channel and reference the original message ID.
5. Technical evidence stays in the project's normal progress/report files.
   Mail contains only the summary, request, and evidence link.
6. Do not edit or stage unrelated Worker changes when writing mail.
7. Commit repository-local mailbox files only to an approved private
   repository whose policy permits coordination metadata. In a public
   project checkout, keep this directory untracked and locally excluded.
8. Never pull, rebase, or switch a dirty Worker branch merely to deliver mail.
9. Do not inject input into an independent running CLI session. The Worker
   reads its mailbox at a safe turn boundary.

## Worker Startup and Shutdown

At startup, the Worker:

1. determines its stable Agent ID;
2. reads its incoming repository-local channels;
3. reads
   `Profession/EngineerLeader/Skills/orchestrate-engineering-development/references/worker-handoff-protocol.md`
   from the workflow checkout;
4. self-registers in the private registry if needed;
5. sends a central or repository-local `HELLO` to any relevant Agent when
   useful.

Before ending a milestone, the Worker:

1. updates the project's authoritative handoff;
2. sends a `STATUS` message to the assigned leader ID;
3. includes evidence and the exact next action;
4. responds to outstanding leader requests.
