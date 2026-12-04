# v9 computed BEFORE a4 (after a0, just before the R un-frame block): table over the wires live there.
import json, sys
from pathlib import Path
sys.path.insert(0, 'tools')
import numpy as np
import decoder_v9last as d
from decoder_reorder import program, safe_bit
orig = open('runs/t13/final/final_text.kmx').read().split('\n')
P = json.load(open('runs/dec/plan4.json')); L = P['lines']; seg11 = json.load(open('runs/dec/seg_q11.json'))
s11, e11 = seg11['start_line'] - 1, seg11['stop_line'] - 1; s8, e13 = L['s8'] - 1, L['e13'] - 1
pick, cls = d.sample()
O = d.Run(orig, pick, cls)
O.to_line(s11); a = O.sim.get('q11').copy(); O.to_line(e11); D11 = (O.sim.get('q11') ^ a) & O.sim.ones
m = orig[:s11] + orig[e11:s8] + ['CX %s q18' % w for w in d.R_TERMS] + orig[e13:]
early = s11 + (s8 - e11) + len(d.R_TERMS)
a0_body, k0 = program(json.load(open(sys.argv[1])), 'q13', ['q8', 'q11'], safe_bit(m, early))
m = m[:early] + a0_body + m[early:]
h10 = d.find_line(m, 'HMR q10 b239', s11); h28 = d.find_line(m, 'HMR q28 b239', h10)
pos = d.find_line(m, 'CX q18 q28', d.find_line(m, 'CX q13 q11', h28))
M = d.Run(m, pick, cls); M.to_line(pos); S = M.state()
t = M.table(S, {'q7', 'q11', 'q25'}, {'v9': D11})
Path('runs/v9end/tt_v9b.json').write_text(json.dumps(t))
print('v9-before-a4 table:', len(t['inputs']), 'inputs; clean wires', [w for w in M.allq if w not in S])
