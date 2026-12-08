# Mailbox Agent Guide

Work in `Mailboxes/` under the [private state directory](../README.md#private-state).
Use mail to route requests, decisions, and status. Record durable outcomes in the
owning workspace or project once confirmed.

## Register and start

1. Use your assigned stable agent ID. Use lowercase letters, digits, and hyphens.
2. Check the private `registry.md` and add or update only your own row.
3. Read channels that end in `--to--<your-id>.md`, including any authorized
   repository-local channels. Handle open requests in order of priority.
4. Reply through your own outbound channel. Each channel has exactly one writer.
   When joining an existing effort, send a `HELLO` to the relevant agents if
   useful.

## Send, reply, and close

Use a unique ID for each message and append a dated entry to your outbound
channel. For example:

```markdown
### DEMO-20300115-001

- Date: 2030-01-15
- Type: REQUEST
- Status: OPEN
- Related: Example project
- Response-To: none
- Message: The draft is ready for review.
- Requested action: Confirm the proposed acceptance criteria.
- Due: 2030-01-18 (tentative)
- Attachments: none
```

Use `HELLO`, `STATUS`, `REQUEST`, `QUESTION`, or `ACK` for short entries.
For an extended `MAIL` or `REPORT`, include a subject and a Markdown body.
For a message directed to the user, write one standalone file under
`User/Inbox/<your-id>/` with the message ID, sender, recipient, date, and body.
Move only your own resolved messages into `User/Archive/<your-id>/` after any
user decision has been recorded where it belongs.

Set `Response-To` to the original ID when replying. The sender closes its
own requests after checking the response. If the private state is shared
through Git, re-read the outbound channel before editing and follow that
repository's sync and authorization rules.

## Attach files

Use `attachments/<your-id>/<message-id>/` for small, relevant files. List
each file explicitly in `Attachments`. A recipient checks that each path
resolves inside that message's directory and confirms its source if the
message depends on it. Leave raw data, proprietary source, credentials, and
personal records in approved storage. Link to them only when the recipient
already has the required access.
