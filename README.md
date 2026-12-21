# RV32I Processor in SystemVerilog

A five-stage SystemVerilog processor with selectable forwarding, a single-cycle comparison core and an on-chip trace design. Forwarding reduced cycles by **29.3%** on a C sorting workload. The forwarded core routed in **1,995 LUTs** on an XC7A100T with a 25 ns out-of-context constraint.

[Architecture](docs/architecture.md) · [Verification matrix](docs/test_matrix.md) · [Engineering report](docs/report.md) · [FPGA results](docs/report.md#results-and-timing-limits) · [Reproduce the build](docs/report.md#reproduction)

![datapath](evidence/01-datapath.svg)

## What is implemented

* RV32I integer instructions, FENCE, ECALL and EBREAK in a bare-metal system, with precise stops for illegal instructions and misaligned or unmapped accesses. [Core specification](docs/spec.md)
* Single-cycle core and a five-stage pipeline sharing one decoder, ALU, register file, memory wrapper and retirement format. The pipeline runs with forwarding off (interlock, WB-to-ID bypass) or on (EX/MEM and MEM/WB forwarding, one-bubble load-use). Design notes: [docs/architecture.md](docs/architecture.md).
* A 16-entry trace buffer that records every pipeline stage each cycle and freezes a configurable number of samples after a stall or redirect.
* A regression that builds every program, simulates all three configurations, and compares every retired instruction with the reference model. Coverage: [docs/test_matrix.md](docs/test_matrix.md). Bugs found along the way: [docs/bugs.md](docs/bugs.md).

## Results

Ubuntu 24.04 under WSL, GCC 13.2, Icarus 12. [Regression log](evidence/validated.log) · [Results JSON](evidence/results.json) · [Functional bins](evidence/bins.txt)

* 38 directed programs and 10 seeded programs × 3 configurations = 144 differential simulations. All 38,385 retirement and stop records matched. Three trace tests and two negative controls brought the total to 149.
* [13/13 mutations detected](evidence/isolated.log). The first-operand forwarding priority assertion caught a stale bypass. A separate cocotb unit test and [SAT proof](evidence/formal.txt) check the branch comparator.
* Vivado 2026.2 routed both Artix-7 targets. XSIM reproduced the checksum after reset at RTL and on both synthesized and routed functional netlists. The [100T slow-corner simulation](docs/report.md#post-route-delay-experiment) passed with explicit pulse settings. One alternate simulator configuration timed out. No physical testing or bitstream. Board clock skew and I/O remain outside this experiment.

| Workload | Retired | Single-cycle | Interlocked | Forwarded | Cycle reduction |
| --- | ---: | ---: | ---: | ---: | ---: |
| C fill, insertion sort and checksum | 7,393 | 7,394 | 13,089 | 9,258 | 29.3% |
| Seeds 1–10 | 4,743 | 4,753 | 8,743 | 5,772 | 34.0% |

![Vivado Device view of the routed XC7A100T checkpoint](evidence/device.png)

The cyan placement cluster shows the demo system in the XC7A100T device view. See the [timing report](evidence/xc7a100tcsg324-1/route-timing.rpt) for path delays.

Cycle reduction = (cycles_off - cycles_on) / cycles_off. Cycle counts depend on the compiler, so `demo.c` built with a different GCC gives different numbers.

## Run it (Windows PowerShell)

```powershell
git clone https://github.com/youssefamarir/rv32i-core.git
cd rv32i-core
python tools/run_tests.py
```

The runner finds `iverilog`/`vvp` on `PATH` or in `C:\msys64\ucrt64\bin`, and finds `riscv32-esp-elf-gcc` from PlatformIO. To point it somewhere else:

```powershell
$env:SIM_BIN = 'C:\msys64\ucrt64\bin'
$env:RV_GCC  = Join-Path $env:USERPROFILE '.platformio\packages\toolchain-riscv32-esp\bin\riscv32-esp-elf-gcc.exe'
```

It exits with 0 only when every check passes. Logs and per-test artifacts go to `build/` (ignored by Git); a failing run saves the disassembly, both traces and a waveform under `build/fail/`.

| Command | Purpose |
| --- | --- |
| `python tools/run_tests.py --only smoke,p_loaduse --configs pipe_fwd` | Subset of tests or configurations |
| `python tools/run_tests.py --seeds 11,12,13` | Other random seeds |
| `python tools/run_tests.py --vcd` | Keep a VCD for every simulation |
| `python tools/mutation_check.py` | Inject 13 RTL bugs and confirm each one fails the regression |
| `python tools/make_evidence.py` | Regenerate the waveform and log images (needs `pip install matplotlib`) |
| `python tools/trace_decode.py build/trace/p_loaduse.tdump` | Print a captured trace |

Smoke test by hand:

```powershell
$tools   = Join-Path $env:USERPROFILE '.platformio\packages\toolchain-riscv32-esp\bin'
$gcc     = Join-Path $tools 'riscv32-esp-elf-gcc.exe'
$objcopy = Join-Path $tools 'riscv32-esp-elf-objcopy.exe'
New-Item -ItemType Directory -Force build | Out-Null
& $gcc -march=rv32i -mabi=ilp32 -nostdlib -nostartfiles -mno-relax '-Wl,--no-relax' -T firmware/link.ld -o build/smoke.elf firmware/smoke.S
& $objcopy -O binary build/smoke.elf build/smoke.bin
python tools/mkhex.py build/smoke.bin build/smoke.hex
iverilog -g2012 -Wall -s core_tb -o build/smoke.vvp -f sim/files.f
vvp build/smoke.vvp
gtkwave build/smoke.vcd
```

Add `-P core_tb.PIPELINE=1 -P core_tb.FORWARD=0` (or `1`) to the `iverilog` line for the pipeline.

## Evidence

The [pipeline trace viewer](docs/pipeline.html) replays five Icarus VCD captures. Download the HTML file and open it locally. In `p_loaduse`, the dependent ADDI stalls at cycle 6, EX receives a bubble at cycle 7, and WB forwards the loaded value at cycle 8. [View the capture](evidence/trace-lab.png) or [inspect the cycle trace](evidence/trace-p_loaduse.txt).

| Image | Shows |
| --- | --- |
| [01-datapath.svg](evidence/01-datapath.svg) | Pipeline datapath, bypass paths, hazard and redirect control, trace tap points |
| [02-smoke-wave.png](evidence/02-smoke-wave.png) | Smoke test on the single-cycle core: store of `0x0000000c` to `0x80000000`, EBREAK |
| [03-load-use-wave.png](evidence/03-load-use-wave.png) | Load-use hold, EX bubble, and MEM/WB forward giving `x6 = 42` |
| [04-branch-flush-wave.png](evidence/04-branch-flush-wave.png) | Taken branch clearing IF/ID and ID/EX; the wrong-path store never commits |
| [05-regression.png](evidence/05-regression.png) | Regression command, counts, and result |
| [06-trace-demo.png](evidence/06-trace-demo.png) | Decoded trace capture triggered on a stall, plus the forwarding cycle comparison |

The VCDs behind the waveform images are in `evidence/` as well.

## Layout

```text
rtl/        processor, decoder, ALU, branch unit, register file, memory wrapper, trace buffer
sim/        self-checking testbenches and source list
firmware/   smoke test, directed tests, C demo, startup code, linker script
tools/      ROM conversion, reference model, random generator, regression, trace decoder, evidence
fpga/       Artix wrapper, XDC and Vivado scripts
docs/       ISA contract, architecture, verification matrix, trace viewer, engineering report
evidence/   images, logs, VCDs
```

The numbered regression and trace images preserve the original Windows run. Use the linked Ubuntu report for the current measurements.
