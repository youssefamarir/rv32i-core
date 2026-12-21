# Milestone status

Baseline 7a2cafee8925f435e8643a8322719020f006e7e4, development branch codex/artix-validation. [Review and publication history](https://github.com/youssefamarir/rv32i-core/pull/1) · [Engineering report](report.md)

| Stage | Status | Evidence or next action |
|---|---|---|
| Audit and reproduction | Completed and verified | [Baseline](../evidence/baseline.log). Native Icarus was absent. Existing Ubuntu WSL reproduced all 149 runs. The prior project used SV and Python subprocesses. |
| Core contract and integration | Completed and verified within scope | [Specification](spec.md), [architecture](architecture.md). Retained original datapaths. Added FPGA initialization and simulation assertions. |
| Verification | Completed and verified within scope | [Regression](../evidence/validated.log), [bins](../evidence/bins.txt), [mutants](../evidence/isolated.log), [branch proof](../evidence/formal.txt). No full-core proof or ISA certification. |
| Vivado environment | Completed and verified operationally | Vivado 2026.2 launched in Tcl and GUI. XSIM, synthesis and route ran on both requested parts. No private licensing data retained here. |
| FPGA implementation | Completed and verified out of context | [100T](../evidence/xc7a100tcsg324-1/) and [35T](../evidence/xc7a35tcpg236-1/). Both met modeled setup and hold. Both passed functional netlist restart. |
| Post-route timing simulation | Verified with specified settings | [100T experiments](report.md#post-route-delay-experiment). Default and explicit pulse settings passed. Rejection-only transport timed out. |
| Physical bring-up and bitstream | Not applicable to subsystem | Future board wrapper, clocking, I/O and complete DRC required. |
| Benchmark | Completed and verified | C sort, ten seeded workloads and hazard microtests. Cycle comparisons only. |
| Teaching | Completed, learner review pending | [Course](course.md), [trace replay](pipeline.html), [interview practice](interview.md). Use the labs to check answers. |
| CI | Automated | [Runs](https://github.com/youssefamarir/rv32i-core/actions). Local Vivado separate. |

Priorities for a follow-up are board-level clock and I/O integration, a BRAM latency experiment and a second ISA oracle. Compare each change against the recorded retirement streams before comparing performance.
