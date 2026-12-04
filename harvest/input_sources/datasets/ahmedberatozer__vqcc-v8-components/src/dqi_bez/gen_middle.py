"""Write agent14's middle stage (conversion + 11-Toffoli scan + inverse conversion) with the
round17 central-Bezout conversion circuits produced by gen_r17_conv.py.

Run from initial_experiments/6/agent14 with env14.sh.
Usage: python gen_middle.py <conv_prefix> <out.scan.kmx>
"""
import sys, json
import kickmix as km
from raw_cf_synthesize_destructive import layout
from schur_amplitude_scan import write_scan
from schur_extract import body, mapped, BRE

prefix, out = sys.argv[1], sys.argv[2]
N, M = 70, 4095
n = N // 2


def write_middle(f, N, M, private, nn, bb, scratch, fwd, inv):
    rows = []; held = 12 * (n - 1)
    used = []

    def emit(c):
        ports = {**{f'A{i}': w for i, w in enumerate(nn)}, **{f'B{i}': w for i, w in enumerate(bb)}}
        qm = {q.id: v for name, word in ports.items() for q, v in zip(c.register_data[name], word)}
        missing = [q for q in range(c.num_qubits) if q not in qm]
        available = [q for q in scratch if q not in qm.values()]
        assert len(missing) <= len(available)
        qm.update(dict(zip(missing, available)))
        used.append(max(qm.values()))
        f.write(BRE.sub(lambda x: f'b{private + int(x[1])}', mapped(body(c), qm)))
        rows.append(dict(Q=c.num_qubits, T=c.operation_statistics().num_toffoli_like, max_qubit=max(qm.values()), bits=c.num_bits))

    emit(fwd)
    scan = write_scan(f, N, M, private + held, (nn, bb), scratch)
    emit(inv)
    return dict(components=rows, **scan, middle_T=sum(r['T'] for r in rows) + M * scan['kernel_T'])


L = layout(N)
private = 12 * M + 24 * n * (n - 1) // 2 + 24 * n
live = {q for w in L['N'][:n] + L['B'][:n] for q in w}
scratch = [q for q in range(12 * N + 240) if q not in live]
fwd = km.Circuit.from_file(f'{prefix}_fwd.kmx', format='kmx')
inv = km.Circuit.from_file(f'{prefix}_inv.kmx', format='kmx')
with open(out, 'w') as f:
    f.write(f"X q{L['B'][n][0]}\n")
    middle = write_middle(f, N, M, private, L['N'][:n], L['B'][:n], scratch, fwd, inv)
    f.write(f"X q{L['B'][n][0]}\n")
print(json.dumps(dict(middle=middle, scratch_head=scratch[:40], max_live=max(live))), flush=True)
