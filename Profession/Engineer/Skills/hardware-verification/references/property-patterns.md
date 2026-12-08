# SystemVerilog Property Patterns

## Named Proposition

Wire a proposition and its formal statement together:

```systemverilog
wire selected_final_value_is_correct_signal =
    ap_rst || !transaction_result_is_observable ||
    mem_a[selected_index] == selected_expected_value;

// The selected array element satisfies the source postcondition at completion.
always @(posedge ap_clk)
    assert property (selected_final_value_is_correct_signal);
```

Use a semantic name that describes the fact. Avoid `p1`, `I3`, `O2`, or a name
that merely repeats its file number.

## Implication Without `|->`

The Yosys frontend used by this flow can reject SVA implication syntax such as
`|->`. Encode implication directly as Boolean logic:

```systemverilog
wire selected_write_data_is_correct_signal =
    ap_rst ||
    !(a_we0 && a_address0 == selected_index) ||
    a_d0 == selected_expected_value;
```

This is `write_to_selected_index -> correct_data`, with reset folded into the
same proposition.

Do not write a procedural `if` solely to express an implication:

```systemverilog
// Avoid this style.
if (!selected_location_has_been_written)
    assume property (selected_unwritten_location_retains_entry_value_signal);
```

Prefer:

```systemverilog
wire selected_unwritten_location_retains_entry_value_signal =
    ap_rst ||
    selected_location_has_been_written ||
    mem_a[selected_index] == selected_entry_a;

// An unwritten BRAM location retains its entry value.
always @(posedge ap_clk)
    assume property (selected_unwritten_location_retains_entry_value_signal);
```

## Universal Array Property

Reduce a universal property over a finite array to one arbitrary index:

```systemverilog
localparam integer N = 1024;
localparam integer INDEX_WIDTH = 10;

(* anyconst *) wire [INDEX_WIDTH-1:0] selected_index;

wire selected_processed_prefix_value_is_correct_signal =
    ap_rst ||
    !({1'b0, selected_index} < committed_prefix_boundary) ||
    mem_a[selected_index] == selected_expected_value;
```

Because `selected_index` is unconstrained and constant across the trace, a proof
for it establishes the pointwise formula for every legal index. Add an explicit
`selected_index < N` assumption when the bit width represents values outside
the array range.

Use separate arbitrary indices only when the mathematical statement genuinely
quantifies over multiple independent elements, such as `forall x, y`.

## Entry Value and `\old`

Represent a source-level entry value with a symbolic snapshot:

```systemverilog
(* anyconst *) wire [31:0] selected_entry_a;

initial begin
    assume property (mem_a[selected_index] == selected_entry_a);
end
```

If the proof reads the current memory later, establish why the entry value is
preserved. Use a proved memory model fact or an explicit trusted memory
contract. The initial equality alone does not constrain later memory values.

## Processed Prefix and Unprocessed Suffix

Translate the common Frama-C pair as:

```systemverilog
wire selected_processed_prefix_value_is_correct_signal =
    ap_rst ||
    !({1'b0, selected_index} < committed_prefix_boundary) ||
    mem_a[selected_index] == selected_expected_value;

wire selected_unprocessed_suffix_value_is_unchanged_signal =
    ap_rst ||
    !({1'b0, selected_index} >= committed_prefix_boundary) ||
    mem_a[selected_index] == selected_entry_a;
```

Derive `committed_prefix_boundary` from the actual observable write event:

```systemverilog
always @(posedge ap_clk) begin
    if (ap_rst)
        committed_prefix_boundary <= 0;
    else if (a_ce0 && a_we0)
        committed_prefix_boundary <= {1'b0, a_address0} + 1'b1;
end
```

Do not substitute an issued HLS loop index without checking pipeline alignment.

## Same-Layer Assertions

Assert independent source invariants together:

```systemverilog
always @(posedge ap_clk) begin
    assert property (loop_index_is_within_array_signal);
    assert property (selected_processed_prefix_value_is_correct_signal);
    assert property (selected_unprocessed_suffix_value_is_unchanged_signal);
end
```

Do not add labels to named-wire assumptions or assertions. The wire name
already identifies the obligation in source and solver diagnostics. Use a
short comment when an assumption needs provenance or trust-boundary context.

## Reusing a Proved Lemma

Restate the exact proved proposition in the dependent property file:

```systemverilog
wire selected_processed_prefix_value_is_correct_signal =
    ap_rst ||
    !({1'b0, selected_index} < committed_prefix_boundary) ||
    mem_a[selected_index] == selected_expected_value;

// Proved independently in lemma0.
always @(posedge ap_clk)
    assume property (selected_processed_prefix_value_is_correct_signal);
```

Keep the `lemma0` assertion task as evidence. An assumption in the final task
does not by itself prove the lemma.

## Completion Visibility

Sample correctness only when memory effects are observable:

```systemverilog
reg transaction_result_is_observable = 1'b0;

always @(posedge ap_clk) begin
    if (ap_rst)
        transaction_result_is_observable <= 1'b0;
    else if (ap_done)
        transaction_result_is_observable <= 1'b1;
end
```

If `ap_done` can coincide with a nonblocking final BRAM write, define or trust a
completion contract that maps the observable result point to the full commit
boundary. Do not assert final memory contents at a pre-write observation point.

## Harness Boundary

Keep these in a shared harness:

- reset/start generation;
- DUT instantiation;
- BRAM model;
- legal environment constraints;
- entry snapshots and ghost history;
- stable observation signals used across layers.

Keep these in the relevant `property.sv` or trust include:

- the complete named proposition;
- its reset and implication guards;
- its `assume property` or `assert property` statement;
- a short semantic comment.

Avoid a large include whose behavior changes through dozens of preprocessor
defines. It obscures which assumptions each proof actually uses.
