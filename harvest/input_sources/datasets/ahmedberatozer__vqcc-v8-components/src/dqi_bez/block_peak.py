"""Max qubit index and Toffoli count per composed block (header/ef/sf/middle/si/ei) of a raw-CF kmx."""
import sys, re
C = '/home/omen/vqcwork/jday_work/QuantumAI/initial_experiments/6/agent14/candidates/'
path = sys.argv[1]; mid_lines = int(sys.argv[2]) if len(sys.argv) > 2 else None


def body_lines(p):
    k = 0
    with open(p) as f:
        for line in f:
            if not (line.startswith('REGISTER') or line.startswith('APPEND_TO_REGISTER')):
                k += 1
    return k


h = sum(1 for _ in open(C + 'raw_cf_destructive_n70_m4095.headers'))
ef = body_lines(C + 'schur_extract_raw_compact_n70_forward.kmx')
sf = body_lines(C + 'raw_cf_synthesize_destructive_n70_forward.kmx')
mid = mid_lines if mid_lines else body_lines(C + 'raw_cf_destructive_n70_m4095.scan.kmx')
bounds = [('header', h), ('ext_fwd', h + ef), ('syn_fwd', h + ef + sf), ('middle', h + ef + sf + mid), ('syn_inv+ext_inv', 10**12)]
Q = re.compile(r'\bq(\d+)\b')
stats = {name: [0, 0] for name, _ in bounds}
bi = 0
with open(path) as f:
    for i, line in enumerate(f):
        while i >= bounds[bi][1]:
            bi += 1
        name = bounds[bi][0]
        if name == 'header':
            continue
        qs = Q.findall(line)
        if qs:
            mx = max(map(int, qs))
            if mx > stats[name][0]:
                stats[name][0] = mx
        op = line.split(' ', 1)[0]
        if op in ('CCX', 'CCZ', 'CSWAP'):
            stats[name][1] += 1
for name, (mx, t) in stats.items():
    print(f'{name:18s} max_qubit {mx:4d} toffolis {t}')
