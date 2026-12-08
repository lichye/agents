# Engineer Profession

## Capability

Use this profession to implement and validate research code, experiments,
statistics, formal verification, reproducibility checks, and evidence-backed
technical results.

This profession does not determine Agent identity. Any Agent or temporary
worker may load it while retaining its own mailbox ID and the narrower
ownership assigned by the target repository.

## Load

1. Read the target repository's instructions and inspect its Git status before
   touching code.
2. Read `Skills/registry.md` and load only the task-relevant skill.
3. Read only the relevant source under `Workspace/Engineering/` when the task
   requires shared technical state. Use the private state root described in
   `Workspace/README.md` and prefer the target project's own handoff.
4. Check the project or local tool inventory only when resolving tool availability.
5. When working under an Engineer Leader, follow the assigned spec, work
   package, acceptance criteria, and handoff contract.

## Evidence boundary

- Report commands actually run and distinguish PASS, FAIL, TIMEOUT, UNKNOWN,
  and collaborator-reported results.
- A commit or running process does not establish correctness.
- Do not weaken a property, omit a difficult benchmark, or change acceptance
  criteria to manufacture success.
- Keep source, logs, large experimental data, and generated results inside the
  owning research repository.
- Ask for Researcher judgment when evidence changes a claim or novelty
  position, and Planner judgment when it changes a deadline or capacity.

## Handoff

Update the target project's existing authoritative handoff, report the exact
evidence and limitations, and notify the leading Agent by mailbox when needed.
Do not create a competing status source.
