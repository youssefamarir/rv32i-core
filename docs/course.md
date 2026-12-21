# From a single bit to a routed processor

Work through one section at a time. In each lab, write a prediction, run the experiment, then use the answer to explain any disagreement. Source paths are relative to the repository root. [Setup and commands](report.md#reproduction) · [Datapath](../evidence/01-datapath.svg) · [Open the downloaded trace lab locally](pipeline.html). All viewer cycles are sampled from Icarus VCDs before rising edges, with committed register values shown after that edge.

![Measured load-use dependency at cycle six](../evidence/trace-lab.png)

Cycle 6 in the replay. The LW in EX is producing t0 for the ADDI in ID. Step forward twice to see the bubble followed by WB forwarding.

## 1 · Digital logic

A wire carries a value. A gate transforms it. A flip-flop remembers a value at a clock edge. A mux selects one of several values. A latch is transparent while enabled, which can produce accidental memory if a combinational path lacks a default.

In rtl/rv_regfile.sv, rv_regfile declares 32 words. The rd1 assignment selects zero when ra1 is zero, otherwise the indexed word. rd2 does the same independently. At posedge clk, we AND a nonzero wa permits storage. This implements two reads and one write. A change before the edge must meet setup time and remain stable through hold time.

**Lab.** Trace x5 through p_fwd. Write 41 in binary, add one and double it. Why does forwarding matter if reads are combinational? The stored value can still be old. 101001 becomes 101010 then 1010100. If x0 changes, check both read muxes and the write guard. A read mux alone can hide an unwanted physical write.

## 2 · SystemVerilog

A module defines ports. A parameter specializes hardware during elaboration. A logic vector can represent unknowns during simulation. In rtl/rv_alu.sv the case selects an operation. In ALU_SRA, $signed(a) interprets bit 31 as a sign, >>> copies it and b[4:0] limits shifts to 0–31. $unsigned returns the resulting bit pattern. Blocking assignment updates combinational results immediately. Nonblocking assignment schedules register updates together. The source uses always @(*) and always @(posedge clk). always_comb and always_ff also express intent with additional language checks.

**Lab.** Compare 80000000 hex shifted right by 33 in alu. Why might the result be 40000000 instead of c0000000? Logical shift filled zero. Inspect ALU_SRL and the SRA mutant. A testbench may delay time, read files and call $fatal. Those operations do not form this ALU datapath.

## 3 · ISA and encodings

The ISA specifies visible behavior. The microarchitecture chooses how many cycles and paths implement it. In rtl/rv_decode.sv, bits 6:0 select opcode, 11:7 usually encode rd, 19:15 rs1, 24:20 rs2, 14:12 funct3 and 31:25 funct7 for R format. Interpret fields only after choosing the format.

| Format | Decode operation | Example effect |
|---|---|---|
| R | read two sources, choose function | ADD writes low 32 bits of sum |
| I | replicate bit 31 twenty times then append 31:20 | ADDI adds signed offset, LW reads at base + offset |
| S | join 31:25 with 11:7 and extend sign | SW uses rs2 as data |
| B | sign, bit 7, bits 30:25 and 11:8, low zero | conditional PC-relative redirect |
| U | append twelve zeros | LUI writes immediate, AUIPC adds PC |
| J | sign, 19:12, 20, 30:21, low zero | JAL writes PC+4 and redirects |

**Lab.** Decode 00128313. Low opcode 13 hex selects immediate ALU, funct3 zero selects add, rs1=5, rd=6, immediate=1. Why would a negative branch go far forward? Check sign replication. JALR clears target bit zero, then this core checks bit one. Review [stops](spec.md) before assuming a trap handler exists.

## 4 · One instruction per cycle

Follow rv_core_sc in rtl/rv_core_sc.sv. i_addr receives pc_q. Decoder controls select ALU inputs. pc4 adds four. target selects a masked register-relative address or PC-relative sum. wb_data selects memory, link or ALU. On a successful edge, state advances. A fault selects a stop instead.

**Lab.** Follow [smoke](../evidence/02-smoke-wave.png). Predict the signature before viewing the store. Why is a load potentially slow? Fetch, decode, register read, addition, memory read and writeback selection share one period. A wrong link value suggests checking WB_PC4 before the adder. One-cycle instructions do not guarantee the shortest elapsed time.

## 5 · Pipeline overlap

In rtl/rv_core_pipe.sv, pc_f drives fetch. d_inst captures the instruction. e_rs1v captures a decoded operand. m_alu captures the result. w_result feeds writeback. Each valid bit distinguishes work from a bubble. Latency counts stages traversed. Throughput counts completions per unit time.

**Lab.** Select p_fwd and track ADD at 0c hex. In cycles 3, 4, 5, 6 and 7 it occupies IF, ID, EX, MEM and WB. Its two operands are 42, so x6 receives 84. The following store uses that result. Why can a valid-looking PC repeat in an empty slot? Payload registers retain bits. Check valid before interpreting them. Confirm five retirements in ten cycles including stop overhead.

## 6 · Hazards

A read-after-write dependency needs the newest older value. fwd_a and fwd_b check EX/MEM before MEM/WB. id_rs1v and id_rs2v handle WB coincident with decode. A load result is too late for the immediately following EX, so stall_eff freezes fetch and decode and clears e_valid. Separate instruction and data ports avoid a structural conflict. kill_m propagates an older stop, kill_e adds a MEM fault, kill_d also adds a redirect.

| Measured cycle | p_loaduse observation |
|---|---|
| 5 | SW at 0c in EX receives 41 from MEM |
| 6 | SW in MEM, LW at 10 in EX, dependent ADDI at 14 in ID. Hold |
| 7 | LW in MEM, EX empty, same ID and fetch |
| 8 | LW in WB, ADDI receives 41 from WB |
| 9 | SW at 18 uses 42 from MEM |
| 10–11 | ADDI writes x6, signature store reaches MEM then retires |

**Lab.** Compare [load](../evidence/03-load-use-wave.png) and [branch](../evidence/04-branch-flush-wave.png). At cycle 5 in p_branch_flush, BEQ at 0c sees WB on both inputs. At 6 the target 1c enters fetch and two slots are empty. At 7 the branch reaches WB. Why must the wrong-path store disappear before MEM? A store changes memory before its WB record. Check kill_d if a wrong signature appears. A stall preserves work, a squash destroys it.

## 7 · Verification

In tools/run_tests.py, check_program asks refmodel.run for expected events, launches RTL, checks lengths and compares aligned records. A scoreboard associates each expected effect with its actual event. A random seed reproduces stimulus. An assertion checks an invariant locally. A coverage bin asks whether a scenario occurred.

**Lab.** Run smoke with --inject-mismatch. Expect exit 1 and inspect build/fail. Why is equal final RAM insufficient? A later store can hide an earlier wrong write. Read tools/check_branch.py. The sign-bit XOR converts signed order to unsigned order. Compare finite cocotb vectors with sim/branch_proof.sv, which selects sign when signs differ and unsigned order otherwise. A SAT counterexample would expose a disagreement. A mutation surviving requires inspecting stimulus and observability.

## 8 · FPGA fabric

LUTs implement small truth tables, flip-flops store state and configurable interconnect joins logic blocks. Some LUTs implement distributed memory. Block RAM offers dense synchronous storage, DSP slices handle arithmetic and clock resources distribute edges. An ASIC maps into a different standard-cell and memory library.

**Lab.** In rtl/rv_mem.sv, rom_word indexes address bits 11:2. rsh shifts a selected byte into position. d_be selects lanes. A rising-edge write changes only enabled lanes. Predict SH at offset two. Mask c hex selects the upper half. Why zero BRAM? Asynchronous read and static ROM optimization. Compare [utilization](../evidence/xc7a100tcsg324-1/route-util.rpt). If RAM disappears, inspect observable outputs and image initialization first.

## 9 · Vivado

In fpga/build.tcl, read_verilog parses sources in package order. synth_design elaborates parameters and maps logic. opt_design simplifies the netlist. place_design chooses sites, phys_opt_design can improve paths and route_design assigns wires. reports saves the checkpoint and functional netlist at each milestone.

**Lab.** Run the [build](report.md#reproduction), then open route.dcp. Find cpu in the [device view](../evidence/device.png). Why is there no trace memory? Unobserved logic was removed. If XSIM cannot elaborate glbl, inspect fpga/sim.ps1. A bitstream needs an integrated pin-constrained board design. Do not program the subsystem checkpoint.

## 10 · Timing

In fpga/core.xdc, create_clock sets the period, set_input_delay budgets reset arrival and set_output_delay reserves receiver time. Setup slack is required time minus latest arrival. Hold slack is earliest arrival minus required time. WNS is worst setup slack, TNS sums negative endpoint slacks. Positive setup slack can coexist with a hold failure.

**Lab.** Read both paths in [STA](../evidence/xc7a100tcsg324-1/route-timing.rpt). Subtract 12.312 from 25. The implied 12.688 ns includes more than the 12.197 ns data path. Why avoid promising 78.8 MHz? Placement, clock insertion and external timing can change. Slowing the clock generally cannot repair same-edge hold. Investigate min delay and skew.

## 11 · Performance

In firmware/demo.c follow fill, sort and checksum. In tools/run_tests.py report groups cycles by configuration. CPI = cycles / retired. Runtime = cycles / frequency. A stall and a two-slot redirect have different costs.

**Lab.** Reconstruct 9258 cycles from the [report](report.md). Divide 13089 by 9258 for about 1.414× speedup at equal clocks. Why does that differ from 29.3% fewer cycles? Different denominators. If a result changes, compare disassembly and compiler versions before blaming the hardware.

## 12 · Reproducible engineering

Read .github/workflows/rtl.yml. Checkout selects the commit, dependency installation prepares tools, lint and SAT check structure and logic, simulations compare behavior and upload-artifact preserves results even after failure. Separate commercial-tool validation runs locally.

**Lab.** Create a branch, add a directed test to firmware/tests and tools/tests.json, run it, then run the full suite. Link the requirement, test and evidence in [the matrix](test_matrix.md). What if CI is green but only smoke ran? Check the manifest count and artifact. Review the diff for generated files and private paths. A reviewable claim names its commit, configuration, stimulus and limit.
