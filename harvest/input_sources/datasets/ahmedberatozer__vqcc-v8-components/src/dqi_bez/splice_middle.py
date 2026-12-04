"""Replace the middle block (scan.kmx section) of a composed raw-CF circuit (e.g. alex v29 kmx).

Line ranges come from our build's component files (same line counts as v29 for header/ef/sf/scan).
Usage: python splice_middle.py <base.kmx> <new.scan.kmx> <out.kmx>
"""
import sys, hashlib
C = '/home/omen/vqcwork/jday_work/QuantumAI/initial_experiments/6/agent14/candidates/'


def body_lines(path):
    k = 0
    with open(path) as f:
        for line in f:
            if line.startswith('REGISTER') or line.startswith('APPEND_TO_REGISTER'):
                continue
            k += 1
    return k


base, new, out = sys.argv[1:4]
h = sum(1 for _ in open(C + 'raw_cf_destructive_n70_m4095.headers'))
ef = body_lines(C + 'schur_extract_raw_compact_n70_forward.kmx')
sf = body_lines(C + 'raw_cf_synthesize_destructive_n70_forward.kmx')
old_scan = C + 'raw_cf_destructive_n70_m4095.scan.kmx'
sc = body_lines(old_scan)
start, end = h + ef + sf, h + ef + sf + sc
print('header', h, 'ef', ef, 'sf', sf, 'scan', sc, 'range', start, end, flush=True)
ho, hb = hashlib.sha256(), hashlib.sha256()
with open(old_scan) as f:
    for line in f:
        if not (line.startswith('REGISTER') or line.startswith('APPEND_TO_REGISTER')):
            ho.update(line.encode())
with open(base) as fb, open(out, 'w') as fo:
    for i, line in enumerate(fb):
        if i < start:
            fo.write(line)
        elif i < end:
            hb.update(line.encode())
            if i == start:
                with open(new) as fn:
                    for l2 in fn:
                        fo.write(l2)
        else:
            fo.write(line)
print('old middle identical to base middle:', ho.hexdigest() == hb.hexdigest(), flush=True)
print('wrote', out)
