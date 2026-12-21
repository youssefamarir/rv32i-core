# Engineering status

Baseline 7a2cafee8925f435e8643a8322719020f006e7e4 passed 48 programs across three configurations, three trace runs and two negative controls. See evidence/baseline.log. Native Icarus missing, used Ubuntu 24.04 under WSL. Existing harness uses subprocess and an ISA model, no cocotb or CI. ROM loaded hierarchically in simulation, no FPGA boot path. Mutation runner counts tool errors as kills. No board.

Sequence: preserve regression, add deterministic boot and constrained implementation, strengthen checkers and measure coverage, compare netlists, publish evidence and lessons. Gate each step on reproducible output.
