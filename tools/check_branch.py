"""Independent comparator check biased toward sign changes and equality."""
import random
import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def compare(dut):
    rng = random.Random(2026)
    edges = [0, 1, 0x7fffffff, 0x80000000, 0xffffffff]
    pairs = [(a, b) for a in edges for b in edges]
    pairs.extend((rng.getrandbits(32), rng.getrandbits(32)) for _ in range(100))
    for a, b in pairs:
        x, y = a ^ 0x80000000, b ^ 0x80000000
        dut.a.value, dut.b.value = a, b
        for f, want in enumerate([a == b, a != b, False, False, x < y, x >= y, a < b, a >= b]):
            dut.funct3.value = f
            await Timer(1, unit="ns")
            assert int(dut.taken.value) == want, (a, b, f)


if __name__ == "__main__":
    from cocotb_tools.runner import get_runner
    runner = get_runner("icarus")
    runner.build(sources=["rtl/rv_branch.sv"], hdl_toplevel="rv_branch", build_dir="build/unit")
    runner.test(hdl_toplevel="rv_branch", test_module="check_branch", build_dir="build/unit")
