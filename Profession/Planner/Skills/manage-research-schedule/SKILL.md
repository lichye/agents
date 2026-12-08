---
name: manage-research-schedule
description: Maintain the user's daily, weekly, monthly, annual, and long-term research schedule, active or blocked administrative items, review follow-ups, and supervisor-meeting notes. Use when planning dates, closing completed work, moving blocked items, reconciling deadlines, or preparing concise project and timeline updates in a private workspace.
---

# Manage Research Schedule

## Use the current sources of truth

Resolve the following paths from the private state root described in
`Workspace/README.md`.

- Use `Workspace/Planning/Schedule/` for current and completed plans.
- Use `Workspace/Planning/Admin/` for active, blocked, and completed
  administrative work. Keep any itinerary summary to the information needed
  for planning.
- Send technical project-state changes to the authoritative project source or
  `Workspace/Engineering/`; do not recreate technical state in Planning.
- Use the configured private mailbox or draft location for correspondence.

Never store tickets, booking references, visa material, receipts, contracts, bank records, identity documents, or other sensitive files in the workflow checkout.

## Update the plan

1. Confirm today's date, timezone, and the exact dates behind relative phrases such as “next week”.
2. Read the current week and month plans before editing either one.
3. Keep today's list limited to the few tasks that matter now.
4. Separate active work, waiting items, and optional work.
5. Update both week and month views when a change affects the wider plan.
6. Reconcile project notes, deadlines, and completed work so the same item does not remain active elsewhere.
7. Preserve completed records; move a concise summary to the appropriate history location instead of deleting it.

## Calendar check for schedule requests

When the user asks about a schedule, agenda, or what is coming up, also
check their calendar if it is connected and authorized. Report meetings and
other fixed commitments for the coming seven days, including time, location or
remote status, and any conflict with recorded travel. Flag a conflict early;
do not send a response, change an event, or store meeting links without the user's
explicit approval.

Do not keep conference, review, or response items active without a concrete next action.

## Handle status changes

- Close genuinely completed tasks and remove them from active checklists.
- Mark externally blocked work as waiting and record what would let it resume.
- Keep unfinished work active with one clear next action.
- Destroy sensitive temporary material only when the user explicitly requests removal; do not create a backup or commit it.
- Keep active files small and actionable.

## Maintain review and check files

Re-check the latest artifact before updating a review file. Keep only unresolved issues unless a changelog is requested. Refer to stable locations such as a section, figure, table, or file, and provide an actionable replacement or decision.

## Prepare supervisor updates

When asked for weekly report or supervisor-meeting notes, use plain text with short outcome-focused lines:

```text
Recent Updates

<Project Name>
Status
Problem
Question
TODO

Other

Timeline
<date first, then event>
```

Use one project block per active project. Report outcomes rather than implementation effort and keep timeline entries chronological.
