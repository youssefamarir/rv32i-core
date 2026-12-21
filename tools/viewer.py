"""Export Icarus pre-edge state for a small offline pipeline viewer."""
import json
import re
import html
from pathlib import Path


def samples(test):
    names, values, regs = {}, {}, {}
    result = []
    for line in Path(f'build/tests/{test}/pipe_fwd.vcd').read_text().splitlines():
        if line.startswith('#'):
            before = values.copy()
        if line.startswith('$var'):
            _, _, _, key, name, *_ = line.split()
            names.setdefault(name, key)
            continue
        if line.startswith('b '):  # Icarus encodes empty string vectors this way
            continue
        if not line or line[0] not in '01xzb':
            continue
        val, key = line[1:].split() if line[0] == 'b' else (line[0], line[1:])
        if key == names['clk'] and val == '1' and before.get(names['rst']) == '0':
            def get(name):
                return int(before[names[name]], 2)
            pcs = [get('pc_f')] + [get(s+'_pc') if get(s+'_valid') else None for s in 'demw']
            event = '—'
            if get('ret_valid'):
                event = f"Retire PC {get('ret_pc'):04x}"
                if get('ret_rd_we'):
                    reg = 'x'+str(get('ret_rd'))
                    regs[reg] = f"{get('ret_rd_wdata'):08x}"
                    event += f' · {reg} ← {regs[reg]}'
                if get('ret_st_valid'):
                    event += f" · store {get('ret_st_data'):08x} @ {get('ret_st_addr'):08x}"
            elif get('stop_valid'):
                event = 'Stop'
            fw = ['RF', 'MEM', 'WB']
            mux = [fw[get('fwd_'+s)] for s in 'ab'] if pcs[2] is not None else ['—','—']
            result.append([pcs, mux, get('stall_eff'), get('ex_redirect'), event, regs.copy()])
        values[key] = val
    return result


data = {t:samples(t) for t in ('p_loaduse','p_branch_flush','p_fwd','p_store_fwd','p_jalr_fwd')}
assert data['p_loaduse'][6][2] and data['p_branch_flush'][5][3]
assert any('0000002a @ 80000000' in row[4] for row in data['p_loaduse'])
assembly = {}
for test in data:
    listing = Path(f'build/tests/{test}/{test}.dis').read_text()
    assembly[test] = {}
    for line in listing.splitlines():
        match = re.match(r'^\s*([a-f0-9]+):\s+[a-f0-9]{8}\s+([^<#]+)', line)
        if match:
            pc, op = match.groups()
            assembly[test][int(pc, 16)] = html.escape(" ".join(op.split()))
assert assembly["p_loaduse"][16].startswith("lw ")
template = Path("tools/viewer.html").read_text(encoding="utf8")
page = template.replace("/*DATA*/", json.dumps(data)).replace("/*ASM*/", json.dumps(assembly))
Path("docs/pipeline.html").write_text(page, encoding="utf8")
