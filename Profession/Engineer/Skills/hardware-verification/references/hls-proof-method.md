# HLS Proof Method

## Source-to-RTL Mapping

Recover the following correspondence before writing invariants:

| Source concept | RTL observation |
| --- | --- |
| Function call | `ap_start` transaction |
| Function return | observable `ap_done`/`ap_ready` handoff |
| Array argument | BRAM address, enable, write-enable, data, and return-data ports |
| Loop index | exposed HLS formal index or stable internal counter |
| Completed iteration | actual BRAM write/commit event |
| `\old(array[k])` | entry snapshot or symbolic entry value |
| Inner loop | generated child module transaction |
| Inner postcondition | child completion contract |

An HLS loop index usually describes issued work. A source invariant over
already-updated elements describes committed work. In a pipeline, connect the
invariant to a write-derived ghost boundary unless the issued index and commit
point are formally shown to align.

## One-to-One Frama-C Translation

Preserve each source invariant as a named hardware proposition. Common forms
include:

- loop index lies within its source bounds;
- every element below the loop boundary has its computed value;
- every element at or above the boundary retains its entry value;
- a sorted or partitioned prefix/suffix relation holds;
- the inner-loop result establishes the next outer-loop invariant.

Do not count the final postcondition as another invariant. Do not silently add
manually invented RTL lemmas to the one-to-one set.

When a literal source invariant does not prove, check:

1. whether it is actually an invariant at every hardware cycle or only at a
   loop/module boundary;
2. whether the source loop index was mapped to issued rather than committed
   work;
3. whether `\old` values have sufficient history constraints;
4. whether the property belongs on an HLS child module;
5. whether completion is observed before the final write takes effect;
6. whether arithmetic signedness and width match the C semantics;
7. whether the invariant itself is overstrong.

Use simulation to inspect these points. If a property is valid only under a
meaningful phase or boundary guard, add that semantic guard. Do not shrink its
coverage with an arbitrary condition merely to make induction pass.

## Nested-Loop Contract Transfer

For a double loop compiled into parent and child modules, use this chain:

```text
source outer invariant
    -> child precondition at start
    -> child one-pass postcondition at child completion
    -> next outer invariant
    -> final sorted/correct result at parent completion
```

Prove child properties locally. The parent should not constrain or inspect the
child guarantee throughout execution. Consume it at the real completion
handoff only.

If the child contract is not yet proved, temporarily assuming it is a useful
feasibility experiment: it answers whether the proposed contract is sufficient
for the parent proof. Keep that experiment separate and do not report the
overall proof as closed until standalone child evidence exists or the contract
is explicitly moved to `trust/`.

## BRAM Contract Library

Treat recurring BRAM facts as a small reviewed interface library. Candidate
contracts include:

1. An unwritten selected location retains its entry value.
2. The ghost written-set or prefix boundary matches observed writes.
3. A selected write carries the expected data.
4. A selected location is written at most once when the algorithm requires it.
5. Read-only input BRAM contents remain stable throughout a transaction.
6. Synchronous read data corresponds to the prior enabled address.
7. Completion becomes observable only after the final write is committed.

Classify each instance carefully:

- prove it when it follows from the included RTL and explicit BRAM model;
- treat it as an environment constraint when it restricts legal external
  behavior;
- place it in `proof/trust/` when it describes an unmodeled primitive or HLS
  interface guarantee;
- never present a trusted instance as a discharged lemma.

The fact that another component could write an external BRAM is an environment
question. If exclusive ownership during the transaction is required, state it
as an environment constraint or system-level contract.

## Completion Contract

Completion is a reusable hardware concern rather than a source invariant. A
typical contract states:

```text
observable completion -> committed boundary equals array length
```

This contract prevents the final postcondition from sampling memory before the
last nonblocking write is visible. Prove it from control and write events when
possible. Otherwise isolate it under `proof/trust/completion_contract.svh`.

## K-Induction Strategy

Use `mode prove` with an SMT engine and a modest depth that covers the longest
relevant pipeline/control history. Keep one top-level transition system per
proof layer; do not split the machine into unrelated entry, steady-state, and
drain tasks merely because the design has those phases.

Interpret outcomes precisely:

- base and induction pass: the stated task is proved;
- base fails: inspect the counterexample for a real violation, bad reset,
  mistimed observation, or inconsistent environment;
- base passes and induction is `UNKNOWN`: no counterexample was found, but the
  induction hypothesis is insufficient;
- simulation passes: the sampled executions are consistent with the property,
  but no proof exists.

A loop length such as 1024 does not justify a BMC depth of 1024 or more. The
purpose of induction is to avoid full unrolling. A real numeric array bound can
still make the SMT problem expensive; arbitrary-index reduction and semantic
index bounds prevent unnecessary array-wide expansion.

## Debugging Order

When induction fails without a counterexample:

1. Check reset and transaction-start assumptions.
2. Check signedness, width extension, and array bounds.
3. Check the exact cycle on which BRAM reads and writes become observable.
4. Replace issued-index reasoning with a commit-aligned ghost boundary.
5. Check whether a property should be sampled only at loop or module
   completion.
6. Check whether a missing fact is a source invariant, a provable hardware
   lemma, an environment constraint, or a trusted interface contract.
7. Test sufficiency by assuming the proposed contract in a separate
   experiment.
8. Prove the contract independently or declare it trusted.
9. Increase induction depth only when the remaining gap is finite history.

Delete isolated experiments after reaching a conclusion unless they are kept
as explicit proof evidence. Preserve every `.sv` and `.sby` that supports a
published proof claim.

## Automation Direction

Build automation around stable sources rather than benchmark-specific signal
guessing:

1. Extract ACSL contracts and loop invariants through the open-source Frama-C
   frontend.
2. Generate HLS with BRAM array interfaces and reproducible formal observation
   ports or metadata.
3. Match source loops to HLS parent/child modules and loop-control signals.
4. Generate arbitrary-index pointwise propositions for quantified invariants.
5. Generate commit-aligned ghost state from BRAM writes.
6. Instantiate reviewed BRAM and completion contracts.
7. Build dependency layers from invariant and child-contract dependencies.
8. Emit standalone `.sv` and `.sby` evidence for every layer and the final
   property.

Treat completion and standard BRAM semantics as reusable hardware schemas.
Treat source invariants as source-derived obligations. Keep any remaining
hand-written RTL lemma visible so it can be measured as an automation gap.
