# Claude delegation prompt templates

## Worker prompt

```text
You are working in:
<workspace path>

Task type:
<implement | review | document-sync | investigate | summarize>

Task:
<one concrete objective>

Read first:
- <file 1>
- <file 2>

Allowed edits:
- <exact file or directory>

Do not:
- <non-goal or protected file>
- Do not revert unrelated changes.

Acceptance criteria:
- <observable criterion>
- <observable criterion>

Verification:
- <command>
- <command>

Final response:
- List files changed.
- Summarize exact changes.
- Include command results.
- Note limitations and remaining risks.
```

For code, ask for focused tests and at least one realistic smoke run. For a dirty repository, explicitly preserve unrelated changes. For paper or camera-ready work, require minimal edits. For documentation sync, require a search for stale contradictory wording.

## Read-only explorer prompt

```text
In <workspace>, inspect <specific subsystem> only. Do not edit files.

Question:
<one specification or risk question>

Read:
- <source file>
- <source file>

Return concise findings with file and line references. Separate confirmed facts, uncertainty, and suggested checks.
```

## Status or steering prompt

```text
Continue if you are making progress. Stay within the agreed scope.
If blocked on the full target, return the smallest useful partial result with focused verification and the exact blocker.
Prioritize honest PASS, FAIL, or BLOCKED reporting for <critical outcome>.
```

## Review prompt

```text
Review the latest changes in <workspace> for this task:
<original task>

Check the work freely, including scope, source-backed claims, stale contradictions, verification evidence, and generated files.
Do not make broad refactors. Report each issue with the exact location and smallest correction.
```

## Corrective prompt

```text
You are working in <workspace>.

Review finding to fix:
<exact defect and location>

Allowed edits:
- <exact file>

Required correction:
1. <smallest change>
2. Add or adjust a focused test for this omission.

Verification:
- <focused command>
- <realistic smoke command>

Do not reopen unrelated work or weaken the property merely to force a pass.
If the design cannot support the stronger claim, use a source-justified guard and document its scope, or report FAIL/BLOCKED honestly.

Return the files changed and command results.
```
