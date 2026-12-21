"""Disassemble actual retirements once per program, independent of RTL decode."""
from collections import Counter
from pathlib import Path
import json
import re
import subprocess
from run_tests import RV32I, find_gcc, sibling

rows = json.loads(Path('build/results.json').read_text())
assert not rows['failures']
counts, branches, lanes = Counter(), Counter(), Counter()
objdump = sibling(find_gcc(), 'objdump')
for row in rows['results']:
    if row['cfg'] != 'pipe_fwd':
        continue
    name = row['name']
    root = Path('build', 'random' if name.startswith('rand_') else 'tests', name)
    records = [line.split() for line in (root/'pipe_fwd.trace').read_text().splitlines()]
    binary = root/'retired.bin'
    binary.write_bytes(b''.join(int(r[3],16).to_bytes(4,'little') for r in records[:-1]))
    if not binary.stat().st_size:
        continue
    assembly = subprocess.check_output([objdump,'-D','-b','binary','-m','riscv:rv32','-M','no-aliases',binary],text=True)
    ops = re.findall(r'^\s*[0-9a-f]+:\s+[0-9a-f]{8}\s+(\w+)',assembly,re.M)
    assert len(ops) == len(records)-1, name
    for i,op in enumerate(ops):
        counts[op] += 1
        if op.startswith('b'):
            branches[op, int(records[i+1][2],16) != int(records[i][2],16)+4] += 1
        if records[i][7] != '-':
            lanes[records[i][7]] += 1
print('Retirement bins (forwarded pipeline only)')
for op in sorted(RV32I-{'ebreak','ecall'}):
    print(f'{op:8} {counts[op]}')
print('Branch successor PC equal to PC+4 / other')
for op in sorted(set(k for k,v in branches)):
    print(op,branches[op,False],branches[op,True])
print('Store masks',dict(sorted(lanes.items())))
print('Total',sum(counts.values()))
assert set(counts) == RV32I-{'ebreak','ecall'}
