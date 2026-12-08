---
name: hardware-verification
description: Structure, write, debug, and validate readable RTL formal-verification benchmarks, especially HLS-generated Verilog whose source contracts and Frama-C/ACSL loop invariants must be translated one-to-one into SystemVerilog. Use for task-property and layered proof organization, k-induction with SymbiYosys/Yosys, arbitrary-index array properties, nested-loop child-module contracts, BRAM and completion trust boundaries, proof-evidence audits, and formal benchmark packaging.
---

# Hardware Verification

Use this workflow to turn a source-level contract and HLS RTL into a readable,
auditable formal benchmark. Preserve the distinction between the property to
prove, source invariants, environment constraints, proved hardware lemmas, and
trusted interface contracts.

## Confirm Engineering Details Before Mutation

Treat every project-specific design choice as requiring explicit discussion
with the user before implementation. This includes the source and RTL case,
array size, HLS configuration, directory layout, proof hierarchy, precondition,
postcondition, auxiliary properties, assumptions, assertions, trust boundary,
ghost state, solver mode, commit scope, and push target.

Perform read-only inspection to prepare the discussion. Then state the proposed
engineering details concretely and wait for user confirmation before creating,
rewriting, deleting, moving, committing, or pushing project files. Do not infer
permission from a broad goal, `--yolo`, or permission to use tools. Once the
user confirms a detail, implement exactly that detail; do not add adjacent
changes or substitute a different case, contract, property, or proof strategy.

When correcting a misunderstanding, first stop all mutation, undo only the
agent's uncommitted mistake without disturbing user work, and discuss the exact
replacement. Do not create a corrective commit or push until its content is
confirmed.

## Read the Relevant Reference

- Read [benchmark-structure.md](references/benchmark-structure.md) when
  creating, migrating, or reviewing a benchmark directory.
- Read [property-patterns.md](references/property-patterns.md) before writing
  SystemVerilog assumptions, assertions, arbitrary-index properties, or ghost
  state.
- Read [hls-proof-method.md](references/hls-proof-method.md) when translating
  Frama-C invariants, handling HLS pipelines or nested loops, deciding what to
  trust, or debugging failed induction.

## Establish the Proof Boundary

1. Identify the source preconditions, loop invariants, and final
   postcondition separately.
2. Identify the generated RTL top module, child modules, BRAM ports, loop-index
   signals, write/commit events, and completion event.
3. Keep generated RTL unchanged. Expose formal observation ports only when the
   generation flow supports doing so reproducibly; otherwise bind or reference
   stable hierarchy deliberately.
4. Use BRAM interfaces for array arguments in HLS examples. Model their timing
   explicitly in the harness.
5. State which facts are controlled by the environment, which are proved from
   RTL, and which are trusted at an interface boundary before strengthening the
   proof.

Never call an assumption a proved lemma. Never infer correctness merely from a
clean build, a passing base case, a bounded simulation, or an induction result
of `UNKNOWN`.

## Build the Task Property First

Create the unstrengthened task before constructing the proof:

```text
case/
├── rtl/
├── task/
│   ├── Makefile
│   ├── property.sby
│   ├── property.sv
│   └── formal_harness.svh
└── proof/
```

Write the source precondition and postcondition normally and visibly in the
formal package. Translate the precondition into legitimate environment
assumptions and the postcondition into the real final correctness assertion.
Do not omit either contract, replace the postcondition with a diagnostic bug
property, or silently strengthen or weaken either formula.

Put only the DUT/harness, translated precondition, and real postcondition in
`task/`. Do not place proof invariants, trusted implementation contracts, or
hand-written strengthening in the task property. Keep diagnostic assertions in
a separately discussed task; they never replace the functional property.

Run the task property and record its exact status. Treat a failed assertion with a
counterexample as evidence against the modeled property or assumptions. Treat
an induction timeout or `UNKNOWN` as insufficient induction, not as a
counterexample.

## Translate Source Invariants One-to-One

For every Frama-C/ACSL loop invariant:

1. Give it a semantic name derived from its meaning, such as
   `selected_processed_prefix_value_is_correct_signal`. Do not use opaque names
   such as `I3`, `O2`, or `lemma_x` in the property text.
2. Translate universal array quantification with one unconstrained
   `(* anyconst *)` index and assert the pointwise formula.
3. Translate `\old(array[index])` with an entry snapshot or symbolic entry
   value whose stability is established by the harness or an explicit memory
   contract.
4. Map the source loop boundary to the hardware event that commits state, not
   automatically to the currently issued loop index. A pipelined HLS index can
   lead the observable BRAM write by several cycles.
5. Preserve the source invariant's logical coverage. If the literal mapping is
   not inductive, diagnose alignment, hierarchy, history, or missing contracts
   before inventing a hardware-specific lemma.
6. Keep final correctness separate from the invariant set.

Group all independently provable invariants in one `lemma0/property.sv` and
prove their conjunction with one k-induction task when possible. Create a new
proof layer only for a real dependency on previously proved facts.

## Handle Nested Loops by Module Contracts

When HLS emits an inner loop as a child module, use that module as the natural
contract boundary:

1. Prove the inner-loop postcondition on the child module, sampled only when
   the child completion/ready handoff makes the result observable.
2. Prove the child contract from its own precondition and RTL behavior.
3. Consume the completed child guarantee as an assumption in the parent proof.
4. Prove that the child postcondition establishes the next outer-loop
   invariant.
5. Prove that parent completion plus the outer invariant establishes the final
   postcondition.

Do not require a child guarantee throughout the child's execution when only
the completion result is part of its contract. Do not add an ad hoc top-level
handoff lemma merely to force induction; first prove or trust the actual module
interface behavior.

## Layer the Proof by Dependency

Use this interpretation:

- `lemma0/`: all properties proved without assuming another proved lemma;
- `lemma1/`: properties that assume one or more `lemma0` guarantees;
- `lemma2/`: properties that require earlier layers;
- `property/`: the final correctness assertion, assuming only the proved
  invariants and explicit trusted contracts it genuinely needs;
- `trust/`: BRAM, HLS control, completion, or other interface contracts not
  proved from the included RTL model.

The number in `lemmaN` denotes dependency depth, not an individual lemma.
Prefer one property file containing many same-layer assertions over one
directory per assertion.

Minimize the number of proof layers. Create `lemmaN+1` only when its proof
genuinely assumes a guarantee first proved in `lemmaN`; do not add a layer
merely because there is another assertion, invariant, child module, or proof
file. Group all obligations at the same dependency depth into the same
`lemmaN` layer. When different module boundaries require separate top modules,
keep their standalone tasks in the same dependency layer rather than inventing
an artificial ordering.

When a proved lemma is reused, restate the same named Boolean signal as an
assumption in the dependent task. Preserve the earlier standalone `.sv` and
`.sby` as evidence.

## Write Readable Properties

Define every important proposition as a semantically named Boolean wire and
place its wiring beside its `assume property` or `assert property`. Fold reset
and implication guards into that wire. Use short English comments for
assumptions and trusted contracts. Do not add labels to `assume property` or
`assert property`: the named Boolean wire is the obligation's semantic name
and the solver already reports it.

Avoid large macro-controlled property files. Keep a common harness limited to
the DUT, memory model, environment, ghost state, and genuinely shared signals.
Keep proof-layer propositions in that layer's `property.sv`.

Yosys in this flow does not accept full SVA implication syntax reliably.
Encode `antecedent -> consequent` as `!antecedent || consequent` inside the
named Boolean wire. See [property-patterns.md](references/property-patterns.md)
for exact patterns.

## Treat Trust Explicitly

Put unproved but necessary hardware-interface facts under `proof/trust/`.
Typical candidates include:

- an unwritten BRAM location retains its entry value;
- write history matches a commit boundary;
- a selected write carries the expected value;
- a selected location is written at most once;
- observable completion occurs only after the final write is committed.

Trust only facts outside the modeled proof boundary. If the included RTL and
memory model can establish a fact, prove it in a lemma layer instead. Report a
final result that uses trust as **proved under trusted contracts**, not as an
unconditional RTL proof.

## Run and Interpret the Proof

Use a single top-level k-induction task per proof layer:

```sby
[options]
mode prove
depth 24

[engines]
smtbmc boolector
```

Let Yosys elaborate the Verilog and generate the SMT problem through
SymbiYosys. Use a moderate depth sufficient for pipeline/control history. Do
not attempt a BMC depth equal to a 1024-element or multi-thousand-cycle loop
latency merely to reach completion.

Run proof layers in dependency order, then run the final property. Use ordinary
simulation, not BMC, for long behavioral sanity checks and waveform-based
alignment debugging. Simulation can expose an overstrong or mistimed
invariant, but it cannot prove it.

Increasing induction depth can help cover finite pipeline history. Stop
increasing it when the failure is structural: missing state correspondence,
an unconstrained memory history, an invalid invariant, or a module contract
that has not been supplied.

## Preserve Evidence and Report Precisely

For every claimed proof, retain an independent SystemVerilog property file and
SymbiYosys configuration. Solver output directories are generated evidence and
may be deleted with `make clean`.

Before declaring completion:

1. Run every lemma layer.
2. Run the final property proof.
3. Confirm the expected top module and RTL files were elaborated.
4. Inspect assumptions for vacuity or accidental overconstraint.
5. Confirm the final proof assumes only proved or explicitly trusted facts.
6. Clean solver output without deleting `.sv`, `.svh`, `.sby`, or Makefiles.
7. Report each result as `PASS`, `FAIL` with counterexample, `UNKNOWN`, or
   `PASS under trusted contracts`.

Do not say a lemma is supported, nearly proved, or effectively proved. State
whether its standalone proof passed and identify its explicit dependencies.

## Prefer Automation-Compatible Lemmas

Prioritize facts derivable from source annotations or recurring interface
schemas:

- Frama-C loop invariants and postconditions;
- universal-array reduction through an arbitrary index;
- loop-index and committed-prefix correspondence;
- standard BRAM read/write behavior;
- start/ready/done and final-write visibility;
- child-module pre/postcondition handoff.

Avoid benchmark-specific RTL lemmas that require manual reverse engineering
unless the user explicitly accepts them. For future automation, extract ACSL
through the Frama-C frontend, recover loop/module correspondence from HLS
metadata and generated RTL, and instantiate a small reviewed library of BRAM
and HLS-control contracts.
