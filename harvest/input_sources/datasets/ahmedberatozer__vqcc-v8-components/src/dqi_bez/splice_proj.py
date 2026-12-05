"""Insert the projection fragment after the header and replace the middle block.

Usage: python splice_proj.py <base.kmx> <base_mid_start> <base_mid_lines> <proj.kmx> <bit_base> <new.scan.kmx> <out.kmx>
"""
import sys, re
base, start, nlines, proj, bit_base, new, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], int(sys.argv[5]), sys.argv[6], sys.argv[7]
C = '/home/omen/vqcwork/jday_work/QuantumAI/initial_experiments/6/agent14/candidates/'
h = sum(1 for _ in open(C + 'raw_cf_destructive_n70_m4095.headers'))
REG = 12 * 4095
BRE = re.compile(r'\bb(\d+)\b')
end = start + nlines
with open(base) as fb, open(out, 'w') as fo:
    for i, line in enumerate(fb):
        if i == h:
            k = 0
            with open(proj) as fp:
                for l2 in fp:
                    if l2.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
                        continue
                    fo.write(BRE.sub(lambda x: f'b{int(x[1]) if int(x[1]) < REG else bit_base + int(x[1]) - REG}', l2)); k += 1
            print('inserted projection lines', k, flush=True)
        if i < start or i >= end:
            fo.write(line)
        elif i == start:
            with open(new) as fn:
                for l2 in fn:
                    fo.write(l2)
print('wrote', out)
