# Acceptance review protocol

Brief for the independent review worker that gates a delivery. The reviewer
fixes nothing, commits nothing, and spawns nothing; its product is a verdict
with evidence. Its runs are read-only inspections plus at most one execution
of the project's own regression entry point when a claim requires it.

## Stance

Every number, tick, and PASS in the executor's report is a claim to verify,
never a fact to repeat. Executors miscount their own work even when the work
itself is sound — recount everything, including totals that "obviously" add
up. Where the executor pasted a check's output, run your own independent
version of the check rather than re-reading theirs.

## The pass, in order

1. **Protected-artifact immutability.** For artifacts declared immutable
   (frozen corpora, published interfaces, existing test expectations),
   extract their units mechanically (normalize whitespace, strip comments,
   hash per unit) in the before and after states and diff the sets. The only
   acceptable changes are the ones the task book explicitly authorized, named
   one by one. Paste the check's output into the review.

2. **Claim-by-claim re-derivation.** For each substantive claim (a bit-level
   derivation, a cited external clause, a resolved locator), re-derive it
   from the primary source — the struct declaration, the standard's text, the
   file at the cited line — without using the executor's own working notes as
   input. Sample breadth: every high-risk claim, and enough of the routine
   ones to bound the error rate.

3. **Recount the ledger.** Reproduce every count in the delivery report from
   the artifacts on disk: items added, categories touched, dispositions in
   any promise/decision table. Verify each recorded measurement is
   reproducible from surviving artifacts; a measurement whose artifacts were
   overwritten is marked unreproducible and its row must be restated, not
   trusted.

4. **Scope fence audit.** Diff the working tree against the last committed
   state; every touched path must be inside the task book's authorization
   fence, and protected files (build entry points, shared contracts) must be
   untouched unless explicitly authorized.

5. **Semantic spot checks.** Sample the new work with the deliverable's own
   quality rules (direction of justification, duplicate detection against
   existing units, coherence of metadata) rather than only its format.

6. **Consequences hunt.** Ask what this delivery breaks elsewhere: consumers
   of changed outputs, accounting scripts reading changed layouts, docs now
   stating stale facts. New bugs the delivery CREATES are findings even when
   every task-book item passes.

## Verdict

Report PASS/FAIL per pass item with your own evidence attached, then a defect
list ranked by severity, each defect labeled substance (deliverable wrong) or
ledger (record wrong) with the exact location. Relay, do not resolve, any
open questions the executor queued for the owner. Final line: COMMIT-READY
yes/no — no unconditional yes while any defect stands unaddressed.
