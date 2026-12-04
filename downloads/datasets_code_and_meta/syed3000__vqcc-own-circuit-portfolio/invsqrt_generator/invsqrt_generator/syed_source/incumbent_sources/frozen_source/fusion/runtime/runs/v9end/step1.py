# M1 = t13 final text without the q11 segment, with [s8, e13) replaced by the R-wire CX list. Table for a0 at POS0 in M1.
import json, sys
sys.path.insert(0, 'runs/v9end'); from v9common import *
lines = open('runs/t13/final/final_text.kmx').read().split('\n')
P = json.load(open('runs/dec/plan4.json')); L = P['lines']; seg11 = json.load(open('runs/dec/seg_q11.json'))
s11, e11 = seg11['start_line'] - 1, seg11['stop_line'] - 1
s8, e13 = L['s8'] - 1, L['e13'] - 1
r_terms = 'q7,q10,q11,q16,q17,q27,q28,q31,q33,q37,q38,q41,q43,q44'.split(',')
m1 = lines[:s11] + lines[e11:s8] + ['CX %s q18' % w for w in r_terms] + lines[e13:]
open('runs/v9end/m1.kmx', 'w').write('\n'.join(m1))
pick, cls = sample()
O = Run('\n'.join(lines), pick, cls); M = Run('\n'.join(m1), pick, cls)
# original: q13 delta over the a0 segment, F8, q11-segment function
O.to(seg11['start_op']); q11a = O.sim.get('q11').copy(); O.to(seg11['stop_op']); D11 = (O.sim.get('q11') ^ q11a) & O.sim.ones
O.to(P['s8']); q8a = O.sim.get('q8').copy(); O.to(P['e8']); F8 = (O.sim.get('q8') ^ q8a) & O.sim.ones
O.to(P['s13']); q13a = O.sim.get('q13').copy(); O.to(P['e13']); d13 = (O.sim.get('q13') ^ q13a) & O.sim.ones
np.save('runs/v9end/D11.npy', D11); np.save('runs/v9end/F8.npy', F8); np.save('runs/v9end/d13.npy', d13)
h10 = next(i for i in range(seg11['start_op'], len(M.ops)) if M.ops[i][0] == 'HMR' and M.ops[i][1][0] == 'q10')
h28 = next(i for i in range(h10, len(M.ops)) if M.ops[i][0] == 'HMR' and M.ops[i][1][0] == 'q28')
pos0 = M.find('CX', ['q13', 'q11'], start=h28)
M.to(pos0); S = M.state()
free = [w for w in M.allq if w not in S]
t = M.table(S, {'q13', 'q8', 'q11'}, {'q13': d13})
json.dump(t, open('runs/v9end/tt_a0.json', 'w'))
print('M1 written; POS0 op', pos0, 'clean wires there:', free, '; a0 table inputs:', len(t['inputs']), 'q11 in inputs:', 'q11' in t['inputs'])
json.dump(dict(pos0_op=pos0, free=free), open('runs/v9end/step1.json', 'w'))
