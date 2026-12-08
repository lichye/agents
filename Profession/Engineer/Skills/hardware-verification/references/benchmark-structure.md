# Benchmark Structure

## Canonical Layout

Use the following layout for formal verification benchmarks:

```text
benchmarks/
└── collection-or-paper/
    └── case-name/
        ├── rtl/
        ├── task/
        │   ├── Makefile
        │   ├── property.sby
        │   ├── property.sv
        │   └── formal_harness.svh
        └── proof/
            ├── Makefile
            ├── formal_harness.svh
            ├── lemma0/
            │   ├── Makefile
            │   ├── proof.sby
            │   └── property.sv
            ├── lemma1/
            │   ├── Makefile
            │   ├── proof.sby
            │   └── property.sv
            ├── property/
            │   ├── Makefile
            │   ├── proof.sby
            │   └── property.sv
            └── trust/
                ├── memory_contract.svh
                └── completion_contract.svh
```

Omit unused directories. Keep documentation minimal; do not add a README or a
results file at every level. Do not retain generated solver directories.

For paper-derived suites, use a stable collection directory such as
`year-venue/cache-policy/`. Split materially different policies or
designs, such as PLRU and NRU, into separate cases.

## `rtl/`

Store the exact design under verification. For HLS cases, include the generated
top module and all required generated child modules. Do not mix proof harnesses
or modified experimental RTL into this directory.

## `task/`

Define the unstrengthened verification task:

- instantiate the design and memory/environment model;
- state legitimate input and environment constraints;
- state exactly the real correctness property;
- do not assume proof invariants;
- do not assume trusted implementation contracts merely to make the task property
  pass;
- call the entry files `property.sv` and `property.sby`.

Environment constraints are normal task assumptions when they describe the
legal inputs or operating environment. Proof strengthening is not.

## `proof/lemmaN/`

Interpret `N` as dependency depth:

- put every independently provable invariant in `lemma0/property.sv`;
- put a property in `lemma1` only if its proof assumes a `lemma0` result;
- group multiple same-layer properties in one file and one k-induction run;
- use the fewest dependency layers possible: add `lemmaN+1` only for a real
  assumption of a guarantee proved in `lemmaN`, never just for another
  assertion or module;
- when different module boundaries require separate top modules, keep their
  standalone tasks in the same `lemmaN` layer instead of imposing a false
  dependency;
- keep the standalone `.sv` and `.sby` for every claimed layer;
- use semantic Boolean signal names inside the file;
- do not add redundant labels to `assume property` or `assert property`.

Do not create one directory for each assertion. Do not use a macro matrix to
select which assertion is active.

## `proof/property/`

Assert the original final correctness property. Assume only:

1. guarantees proved by earlier lemma layers; and
2. contracts explicitly stored under `proof/trust/`.

Keep the wiring for each assumed or asserted proposition in this file unless it
is a genuinely shared harness signal or an included trusted contract.

## `proof/trust/`

Store assumptions that the proof cannot establish from the included model but
that belong to a declared hardware boundary. Common examples are BRAM behavior,
memory-history correspondence, child black-box guarantees, and completion
visibility after the last write.

Use one short contract file per interface concern. Define named Boolean wires,
then assume them with explanatory comments. Do not label these assumptions as
lemmas or claims of proof.

## Makefile Semantics

Provide simple targets:

```make
.PHONY: proof property clean lemma0 lemma1

proof: lemma0 lemma1 property

lemma0:
	$(MAKE) -C lemma0 proof

lemma1: lemma0
	$(MAKE) -C lemma1 proof

property: lemma1
	$(MAKE) -C property proof

clean:
	$(MAKE) -C lemma0 clean
	$(MAKE) -C lemma1 clean
	$(MAKE) -C property clean
```

Use `property` as the task target and `proof` as the layer target. Make the
dependency order visible rather than relying on an undocumented manual order.

## Evidence Audit

A benchmark is complete only when:

- each claimed lemma layer has its own `.sv` and `.sby`;
- every layer was run successfully;
- the final property was run successfully;
- trusted contracts are visibly separated;
- no generated solver output is required to reproduce the run;
- the status distinguishes unconditional proof from proof under trust.
