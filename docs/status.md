# Validation summary

The [engineering report](report.md) describes the test setup, timing constraints and limits of the measurements. The [test matrix](test_matrix.md) links each architectural requirement to a workload and expected behavior.

| Check | Result | Evidence |
|---|---|---|
| Baseline at `0453f3a` | 149 simulations passed under Ubuntu 24.04 on WSL2 | [Baseline log](../evidence/baseline.log) |
| Architectural equivalence | 48 programs × 3 configurations, 38,385 retirement and stop events matched | [Regression](../evidence/validated.log) · [Per-run results](../evidence/results.json) |
| Pipeline control | One load-use bubble with forwarding enabled. A taken branch clears both younger slots | [Load-use trace](../evidence/trace-p_loaduse.txt) · [Branch trace](../evidence/trace-p_branch_flush.txt) |
| Verification sensitivity | 13 of 13 injected faults detected. Both negative controls failed as expected | [Mutation log](../evidence/isolated.log) |
| Instruction coverage | All 38 retiring instruction types and all seven legal store masks observed | [Functional bins](../evidence/bins.txt) |
| Branch comparator | 1,000 cocotb vectors passed. Yosys SAT proved the combinational truth table for all two-state inputs | [Unit test](../evidence/unit.txt) · [Proof](../evidence/formal.txt) |
| FPGA implementation | Both Artix-7 designs routed and met the 25 ns out-of-context constraint in Vivado 2026.2 | [XC7A100T](../evidence/xc7a100tcsg324-1/) · [XC7A35T](../evidence/xc7a35tcpg236-1/) |
| Functional netlists | Both targets produced checksum `0x742f8832` after reset at synthesis and after routing | [100T XSIM](../evidence/xc7a100tcsg324-1/xsim.txt) · [35T XSIM](../evidence/xc7a35tcpg236-1/xsim.txt) |
| Post-route timing simulation | The 100T passed with default delays and explicit pulse settings. Rejection-only transport timed out | [Slow-corner experiment](report.md#post-route-delay-experiment) |
| Performance | Forwarding reduced the C workload from 13,089 to 9,258 cycles at identical retirement count | [Cycle breakdown](report.md#performance) |

[GitHub Actions](https://github.com/youssefamarir/rv32i-core/actions) runs lint, the comparator proof, simulation and coverage checks. Vivado runs separately. The formal result covers only the branch comparator. Physical board validation and bitstream generation remain outside the scope of the subsystem build.
