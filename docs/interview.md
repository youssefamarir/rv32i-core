# Technical interview practice

## Entry level

| Prompt | Strong answer | Mistake to avoid |
|---|---|---|
| What did you build? | Two implementations of one bare-metal ISA contract. Compare architectural effects while varying pipeline timing. | Claiming Linux support |
| How does a mux differ from a register? | A mux selects a value now. A register stores a value across edges. Observe wb_data and the write port. | Assuming logic declarations imply storage |
| Why nonblocking assignments? | Each stage samples the previous state before updates. Blocking register updates can create simulation races. | Calling all blocking assignments unsynthesizable |
| How is x0 special? | Reads return zero, writes are ignored and dependency matching excludes it. Loads into x0 must still check faults. | Deleting all instructions targeting x0 |
| What is a LUT? | A programmable truth table. Some device LUTs can hold writable distributed memory. | Treating LUT count as gate count |
| What makes a test self-checking? | Explicit expected effects, termination criteria and failure exit. A waveform helps diagnose a mismatch. | Passing a test just because it terminated |

## Intermediate

| Prompt | Strong answer | Mistake to avoid |
|---|---|---|
| Why does ADD use 42 twice in p_fwd? | Two writes to x5 overlap. The younger MEM producer wins over WB independently for both operands. | Giving WB priority |
| What is the repeated PC in p_loaduse? | Fetch is held at 18 hex during cycles 6–7. ID is held, EX becomes invalid. | Counting two executions |
| What does a taken BEQ cost? | EX resolves it, invalidating two younger slots. A correct untaken prediction keeps them. | Charging every branch two cycles |
| Why compare at retirement? | Configurations have different stalls. Event order aligns PC, bits and side effects without matching cycles. | Comparing final signatures alone |
| How is cocotb used? | Python drives rv_branch through VPI, waits for combinational settling and checks 1,000 vectors. Processor runs use a separate SV harness. | Calling all 149 runs cocotb |
| Why measure functional bins? | They reveal unexecuted cases. Both successor classes occurred for all six branches. | Calling this 100% code coverage |

## Advanced

| Prompt | Strong answer | Mistake to avoid |
|---|---|---|
| Can a younger store escape an exception? | A WB stop blocks MEM through kill_m. A MEM fault prevents younger EX advancing through kill_e. Check p_fault_store. | Assuming a later WB cancellation can undo RAM |
| How would you add BRAM? | Register requests and carry destination, size and validity through response. Hold dependent reads and invalidate stale fetch replies. Recheck stall counts. | Swapping memory macros without retiming |
| What did formal establish? | SAT ruled out any two-state input making the branch module differ from a separate comparison formulation. | Extending the proof to the pipeline |
| Where is the critical path? | On 100T, WB destination to fetch enable. Routing contributes 78.6% of data delay. Test placement or replicated control and measure again. | Assuming it must be the ALU |
| Does 12.312 ns WNS guarantee 78.8 MHz? | It gives a fixed-route estimate. Reimplement at that period with the real clock tree and check hold, exceptions and I/O. | Promising board speed |
| Which version is fastest? | The forwarded pipeline saves 29.3% of C cycles versus interlocks. Elapsed time across architectures requires measured clocks for both. | Equating cycles to seconds |

## Whiteboard and debugging

1. Code a priority bypass mux. Start with register data, override with a valid WB match, then override with a valid MEM match. Exclude zero and unused sources. Show why the load interlock is required before selecting MEM.
2. Write a temporal check for a held PC. Save PC and stall_eff each edge. On the next active edge assert equality and !e_valid unless reset. Compare with the end of rtl/rv_core_pipe.sv.
3. Diagnose a correct signature but excess stalls. Check p_x0, source-use flags and destination zero. A correct value can hide a throughput defect.
4. Sketch a one-entry branch predictor. Specify tag, valid, target, training and recovery. Test consecutive branches and wrong targets. This is a design exercise outside the implementation.
5. If routing meets setup but violates hold, inspect the shortest path and clock skew. Verify constraints before asking the router for a delay fix.

## Rehearsal

**30 seconds.** I built single-cycle and pipelined RV32I cores in SystemVerilog and checked them against a Python model at retirement. Turning on forwarding cut a C sorting demo from 13,089 cycles to 9,258. I then routed the system for two Artix-7 devices and used XSIM to check the same checksum after reset. The FPGA evidence comes from Vivado, with physical bring-up still ahead.

**Two minutes.** Start with the pitch. Spend 30 seconds showing p_loaduse cycles 6–8 and why MEM cannot supply the result early enough. Spend 30 seconds explaining how priority inversion is caught by an assertion and why traces include store masks. Close with 30 seconds on asynchronous RAM, area, clock assumptions and the hold margin.

**Ten minutes.** Give two minutes each to the contract and memory map, the datapath and forwarding, the cycle viewer, test effectiveness and the implemented design. End with one optimization hypothesis and a measurement that would disprove it.

**Live demonstration.** Open the README, then docs/spec.md and firmware/tests/p_loaduse.S. Run the single-test command in [reproduction](report.md#reproduction), inspect build/tests/p_loaduse/pipe_fwd.trace and step through docs/pipeline.html. Run .venv/bin/python tools/check_branch.py to show the separate cocotb test. Open the Actions artifact and explain the two negative controls. Start the Tcl build, open a previously completed route.dcp while it runs, select Device, then Reports → Timing → Report Timing Summary. Read the source, destination, logic/routing split and min-delay slack. End on the DRC report and explain the missing board context.
