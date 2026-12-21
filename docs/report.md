# Engineering report · RV32I on Artix-7

## What changed

The original [baseline](../evidence/baseline.log) already had two working cores, a cycle trace buffer, C and assembly workloads, and a Python architectural model. Its 149 simulations reproduced at commit 0453f3a46a7e5e03730cbdda197c81caa3d8e257. The Windows evidence used a different compiler, so keep its cycle counts separate. No architectural failure appeared in that baseline. This release adds deterministic FPGA boot, pipeline assertions, stronger negative controls, isolated mutation, cocotb, formal checks, functional bins, trace replay, CI and two implemented designs. See [status](status.md).

## Verification plan and sign-off

Require exact trace equality, expected stops and signatures, explicit timing checks where specified, successful negative controls and no assertion failures. Require a fully routed design and report setup and hold separately. Gate functional netlists on the same demo checksum after restart. Repeat the full regression after an RTL change. Rebuild FPGA results after any synthesizable change.

| Requirement | Implementation and stimulus | Observed result |
|---|---|---|
| Decode, arithmetic, x0 and memory | rv_decode, rv_alu, rv_regfile, rv_mem · alu, reset_x0, mem_lanes | [Instruction matrix](spec.md) and [directed checks](test_matrix.md) passed |
| Branch truth table | rv_branch · 25 boundary pairs and 100 seeded pairs × 8 encodings | [cocotb](../evidence/unit.txt) passed. [Yosys SAT](../evidence/formal.txt) found no counterexample for any two-state inputs, including unused encodings. Combinational proof, no clock, depth or operand assumptions |
| Interlocks and bypass | rv_core_pipe · p_loaduse, p_fwd, p_store_fwd, p_jalr_fwd | [Load trace](../evidence/trace-p_loaduse.txt) holds PC 18 hex at cycles 6–7, then WB bypass at 8 |
| Kill younger work | p_branch_flush, p_fault_store, p_fault_jump | [Redirect](../evidence/trace-p_branch_flush.txt) at cycle 5 clears ID and EX next cycle. Older MEM fault prevents younger redirect |
| Architectural equivalence | sim/core_tb.sv and tools/refmodel.py · 38 directed and seeds 1–10 | [144 runs](../evidence/results.json) matched 3 × (12,747 retired + 48 stops). Compare PC, word, register effects, aligned store address, data, mask and stop PC/cause |
| Trace and checker | trace_tb, two freeze captures, wrong signature and corrupt record | [Five additional runs](../evidence/validated.log) behaved as expected |
| FPGA integration | artix_top and boot_tb, synchronous reset during execution | [100T](../evidence/xc7a100tcsg324-1/xsim.txt) and [35T](../evidence/xc7a35tcpg236-1/xsim.txt) functional netlists reached 742f8832 after restart |

### RTL review and defect sensitivity

The original decoder and ALU use combinational defaults and explicit signed comparisons. Sequential pipeline updates use nonblocking assignments. Only valid slots may affect state. The register file deliberately leaves x1–x31 uninitialized. A reset clears validity and signature, preserving RAM. Firmware must initialize data before use. The ROM_FILE parameter keeps testbench loading available and selects static initialization for FPGA. Asynchronous reads allow MEM data to reach WB without a second read cycle. A synchronous BRAM substitution would require retiming address presentation or adding response validity, holding dependencies and discarding wrong-path responses. No BRAM benefit was assumed.

Verilator lint passed for the pipeline configuration. Simulation assertions check hold, kill, register write eligibility, legal byte counts and first-source priority. The end-to-end trace checks both source paths. Prior checker weaknesses included treating any child failure as a successful negative test and editing production RTL during mutation. Self-tests now require expected diagnostics. Mutations run in a temporary source tree and require a failure summary. [All 13 faults](../evidence/isolated.log) were detected. Expect arithmetic, decode and bypass errors to diverge at retirement, unnecessary stalls to change counters and squash violations to alter the stream or redirect count. Each log row gives the first actual diagnostic. This sample cannot measure all possible design defects.

[Functional bins](../evidence/bins.txt) count the forwarded pipeline once using GNU disassembly of retired words. All 38 retiring mnemonics appeared, including FENCE. ECALL and EBREAK are stop tests. All six conditional branches had sequential and nonsequential successors. A taken offset of four looks sequential under this metric. All seven legal byte-enable masks occurred. No line, toggle or exhaustive cross coverage was measured. The model shares the specified memory map and test images. No Spike cross-check or full compliance certification.

## Results and timing limits

Vivado 2026.2 build 6713330, non-project, out of context. The 25 ns target models a 40 MHz synchronous subsystem. Reset input and result interface budgets are illustrative, with 3 ns maximum and 0.5 ns minimum input delay and 3/−0.5 ns output delays. No false paths or multicycle exceptions. The signature, written flag and halted output keep the workload observable. Trace and retirement outputs are unused and optimized away. Resource counts include initialized firmware and distributed memory, excluding debug capture and board infrastructure.

| Part and reports | Synth LUT / setup slack | Routed LUT / FF | Remaining LUT / FF | WNS / WHS ns | Routed nets |
|---|---:|---:|---:|---:|---:|
| [xc7a100tcsg324-1](../evidence/xc7a100tcsg324-1/) | 2013 / 14.242 ns | 1995 / 487 | 61405 / 126313 | 12.312 / 0.049 | 1902/1902 |
| [xc7a35tcpg236-1](../evidence/xc7a35tcpg236-1/) | 2013 / 14.000 ns | 1996 / 487 | 18804 / 41113 | 11.224 / 0.097 | 1903/1903 |

Zero TNS, THS, routing errors, DSP and block RAM use on both. All 135/50 RAM tiles and 240/90 DSPs remain respectively. Both fit. On [100T](../evidence/xc7a100tcsg324-1/route-timing.rpt), WB destination to fetch PC enable takes 12.197 ns, 78.6% routing. On [35T](../evidence/xc7a35tcpg236-1/route-timing.rpt), EX source index to ALU control reset takes 13.055 ns, 80.3% routing. Investigate fanout and placement before deepening the ALU. Fixed-route estimates 1000/(25−WNS) give 78.8 and 72.6 MHz. These extrapolations require a new constrained run before use.

**Important limits.** No unconstrained internal endpoints, but Vivado warned that HD.CLK_SRC and reset partition placement were unspecified. Clock skew and boundary delays may change in a parent design. The small hold margins warrant rechecking. Both DRC reports flag CFGBVS-1 (board voltage unspecified) and RTSTAT-10 (written has no internal routable load). OOC omits some connectivity checks. The tool also warned about tile splitting during export. Unused output ports, low instruction address bits and pruned trace storage are expected. No bitstream from this subsystem.

### Post-route delay experiment

On the 100T, export a timesim netlist and slow process corner SDF from the routed checkpoint. XSIM reported successful annotation at boot_tb/dut. A 25 ns clock starts with ten reset cycles. The test releases reset for 50 cycles, resets for three cycles, checks cleared outputs and allows 15,000 cycles to halt with the expected signature.

| XSIM settings | Outcome |
|---|---|
| [Transport with rejection thresholds alone](../evidence/xc7a100tcsg324-1/transport.txt) | Failed at 376,575 ns. [Diagnostic startup VCD](../evidence/xc7a100tcsg324-1/transport-startup.vcd) shows unknown fetch bits by 1,112.840 ns near the first JAL |
| [Default delays with debug typical](../evidence/xc7a100tcsg324-1/inertial.txt) | PASS at 233,025 ns |
| [Transport with explicit rejection and error thresholds](../evidence/xc7a100tcsg324-1/explicit.txt) | PASS at 233,025 ns |

The two transport elaborations differ in the explicit addition of -pulse_e 0 and -pulse_int_e 0 to -transport_int_delays -pulse_r 0 -pulse_int_r 0. This isolates simulator pulse handling as the observed sensitivity. It does not identify a physical glitch or prove the absence of one. Clock, SDF, RTL, firmware and timeout stayed fixed. Retain the failed variant for diagnosis. No fast-corner dynamic simulation or board measurements.

### Performance

C demo fills and sorts 24 elements then checksums them. Each bar is approximately 500 cycles. Cycles include stop overhead. CPI divides elapsed cycles by retirements, excluding the stop from the denominator.

~~~text
Single cycle   ███████████████             7394   1.000 CPI
Interlocked    ██████████████████████████ 13089   1.770 CPI
Forwarded      ███████████████████         9258   1.252 CPI
~~~

7,393 retirements, 930 redirects, 3,831 stalls removed. Forwarded cycles equal 7,393 + 2×930 + 5. At an assumed 40 MHz this would take 231.45 μs. No single-cycle clock was measured. Seeds 1–10 together used 8,743 versus 5,772 pipeline cycles. See [per-program counters](../evidence/results.json).

## Reproduction

Run at repository root. On Ubuntu 24.04 or WSL2 use Python 3.12, Icarus 12, GCC 13.2 and Yosys 0.33. The core runner is standard-library Python.

~~~bash
sudo apt-get update
sudo apt-get install iverilog verilator gcc-riscv64-unknown-elf yosys python3-venv
python3 -m venv .venv
.venv/bin/pip install cocotb==2.0.1
verilator --lint-only --top-module rv_top -GPIPELINE=1 -f sim/files.f
yosys -s sim/branch.ys
.venv/bin/python tools/check_branch.py
python3 tools/run_tests.py --only p_loaduse --configs pipe_fwd --vcd
python3 tools/run_tests.py --seeds 7 --no-selftest
python3 tools/run_tests.py --vcd
python3 tools/bins.py
python3 tools/viewer.py
python3 tools/mutation_check.py
~~~

Run bins and viewer after a complete run. A partial run replaces results.json. Inspect build/fail for the failing trace, seed and disassembly. Set RV_GCC or SIM_BIN if discovery fails. The demo image is build/tests/demo/demo.hex. From PowerShell with licensed Vivado bin on PATH, run sequentially to avoid shared simulator files.

~~~powershell
vivado.bat -mode batch -source fpga/build.tcl -tclargs xc7a100tcsg324-1
./fpga/sim.ps1
./fpga/timing.ps1 -Mode explicit
vivado.bat -mode batch -source fpga/build.tcl -tclargs xc7a35tcpg236-1
./fpga/sim.ps1 -Part xc7a35tcpg236-1 -Stages synth,route
~~~

For the alternate delay runs use -Mode inertial or -Mode transport. The latter deliberately reproduces the failed experiment.

If Tcl cannot launch, confirm the local certificate search path and restart the shell. For a missing glbl module, use the provided simulation script which compiles the Vivado global model. Open build/PART/route.dcp in Vivado to inspect placement. Generated reports live next to that checkpoint. Published reports omit the host field.

### Future physical bring-up · untested

Select the exact board revision and check its schematic and vendor constraints. Add a top-level clock buffer and clock generator for 40 MHz, synchronize reset release after lock and map a checksum comparison and done to LEDs. Set verified pins, I/O standards and configuration voltage. Rerun full timing and DRC before generating a bitstream. Program over JTAG, observe restart and compare against the XSIM checksum. Neither board was connected.
