---
name: delegate-to-claude
description: Prepare, run, steer, and review a bounded task delegated to Claude or Claude Code. Use only when the user explicitly asks to delegate work to Claude, requests a Claude prompt, or asks Codex to coordinate Claude as a worker for coding, documentation, research, review, or investigation.
---

# Delegate to Claude

## Keep delegation bounded

Treat Claude as a worker that proposes a patch or result; keep Codex responsible for scope, evidence, review, and final integration.

1. Turn the user's goal into one independently reviewable slice.
2. Name the exact workspace and a small set of files Claude should read first.
3. Limit the allowed edit scope.
4. State non-goals and protected files.
5. Define observable acceptance criteria.
6. Give verification commands and the required final report format.
7. Review the actual diff and rerun relevant checks before accepting the result.

Do not delegate an entire project under an instruction such as “continue the project”. Separate implementation, paper writing, benchmark expansion, and broad refactoring into distinct slices.

Read [references/prompt-templates.md](references/prompt-templates.md) when drafting a worker, explorer, review, steering, or corrective prompt.

Read [references/project-guardrails.md](references/project-guardrails.md) for delegation involving benchmarks, proof obligations, or local toolchains.

## Choose the execution mode

- Use an interactive Claude session for edits, permission prompts, long-running tools, or mid-task steering.
- Use one-shot non-interactive mode only for small read-only summaries or checks that should finish in one response.
- Start the session from a directory broad enough to read all scoped files.
- Grant only the workspace and verifier access required for the slice.
- If the same permission failure occurs twice, fix the session setup instead of asking Claude to retry indefinitely.
- Allow normal silent intervals for slow verification and poll without interrupting useful progress.

If Claude cannot be invoked, give the user an exact self-contained prompt and later review the pasted output or resulting workspace diff.

## Review independently

Inspect:

- whether the edits stayed inside scope;
- whether unrelated dirty files were preserved;
- whether source evidence supports every claim;
- whether commands actually ran and their output supports the report;
- whether generated or cache files were introduced;
- whether stale contradictory documentation remains.

If the result is defective, send one corrective prompt naming the exact defect, smallest acceptable repair, focused verification, and any forbidden weakening of claims or properties.

## Finish the delegation

Rerun the relevant focused checks and broader required gates locally. Report files changed, verified outcomes, limitations, and remaining risk. Close the worker session after integration.
