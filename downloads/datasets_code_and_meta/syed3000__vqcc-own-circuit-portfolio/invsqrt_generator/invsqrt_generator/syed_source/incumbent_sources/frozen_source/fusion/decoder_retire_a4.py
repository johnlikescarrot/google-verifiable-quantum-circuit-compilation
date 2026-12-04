# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0.
# Credits: Opus and Astra.
"""Root decoder, third layout: the q11-segment output (v9) is computed LAST, where it needs only 2 ANDs.

On the delivered final text (t13) this pass
  1. deletes the q11 accumulation segment (v9 is not available early any more),
  2. replaces a4's segment, the CX a4->R and a0's segment by the CX list of the R wire's linear change,
  3. inserts just before "CX q13 q11" (after the q10/q28 erasures) an exact program for a0 (wire q13),
  4. inserts just before the R un-frame an exact program for a4 (wire q11 there),
  5. inserts right after a4, still before the R un-frame (whose control wire needs v9), an exact program for the missing v9 term into every wire that lacks it
     (one accumulating target, the others by CX pairs around the program),
  6. re-derives the three phase-repair blocks (HMR q13 / q10 / q28) for the new wire values: each debt is solved
     again as a quadratic form over the live address-function wires.
Stages stop early to produce the care tables for the next exact search (tools/minand_sat_multi.py):
  --stage a0     -> M1 text + table for a0
  --stage f8     (needs --a0)            -> table for a4
  --stage v9     (needs --a0 --f8)       -> wire differences at the end + table for v9
  --stage final  (needs --a0 --f8 --v9)  -> final text with repaired phase blocks
Simulation here uses a sample of inputs per address class; nothing counts before the exact full-domain proof and kme.
"""
from pathlib import Path
import argparse, itertools, json, sys
import numpy as np

HERE = Path(__file__).resolve().parent / 'runtime/tools'
sys.path.insert(0, str(HERE))
import kmsim, resynth_seg as rs
from decoder_reorder import program, safe_bit

R_TERMS = 'q7,q10,q11,q16,q17,q27,q28,q31,q33,q37,q38,q41,q43,q44'.split(',')


def sample(n_per=250, seed=21):
    cls_all = rs.address_classes()
    rng = np.random.default_rng(seed); pick = []
    for c in range(128):
        idx = np.flatnonzero(cls_all == c); pick.extend(rng.choice(idx, size=min(n_per, len(idx)), replace=False).tolist())
    pick = np.array(sorted(pick))
    return pick, cls_all[pick]


class Run:
    def __init__(self, lines, pick, cls):
        self.lines = lines
        self.ops, regs = kmsim.parse('\n'.join(lines)); self.xreg = next(iter(regs.values()))
        self.sim = kmsim.Sim(self.ops, self.xreg, xs=(pick + 1).astype(np.uint64)); self.cls = cls
        self.pos = 0; self.allq = kmsim.quantum_wires(self.ops)
        first = np.full(128, -1, dtype=np.int64); np.maximum.at(first, cls, np.arange(self.sim.n)); self.reps = first[first >= 0]
        self.line_op = {op[4] - 1: i for i, op in enumerate(self.ops)}
    def to_line(self, line):
        op = self.line_op[line]
        self.sim.run(start=self.pos, stop=op); self.pos = op
    def state(self):
        return {w: self.sim.get(w).copy() for w in self.allq if self.sim.get(w).any()}
    def bits(self, v):
        return np.unpackbits(v.view(np.uint8), bitorder='little')[:self.sim.n]
    def classconst(self, v):
        b = self.bits(v); lo = np.full(128, 2); hi = np.full(128, -1)
        np.minimum.at(lo, self.cls, b); np.maximum.at(hi, self.cls, b)
        return bool(np.all((lo == hi) | (hi < 0)))
    def table(self, state, exclude, outs):
        inputs = [w for w in sorted(state, key=lambda q: int(q[1:])) if w not in exclude and self.classconst(state[w])]
        cols = [self.bits(state[w])[self.reps] for w in inputs]; ocols = [self.bits(v)[self.reps] for v in outs.values()]
        return dict(inputs=inputs, outputs=list(outs), rows=[[int(c[r]) for c in cols] + [int(c[r]) for c in ocols] for r in range(len(self.reps))])


def find_line(lines, text, start):
    for i in range(start, len(lines)):
        if lines[i] == text:
            return i
    raise SystemExit('line not found: ' + text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('kmx', type=Path); ap.add_argument('--stage', required=True, choices=('a0', 'f8', 'v9', 'final'))
    ap.add_argument('--plan', type=Path, required=True); ap.add_argument('--seg11', type=Path, required=True)
    ap.add_argument('--a0', type=Path); ap.add_argument('--f8', type=Path); ap.add_argument('--v9', type=Path)
    ap.add_argument('--workdir', type=Path, required=True); ap.add_argument('--out', type=Path)
    ap.add_argument('--variant', default='a4first', choices=('a4first', 'b6'), help="b6: q13 is made exactly the original bit (so the R un-frame is correct without the removed output) and the removed output is added after the un-frame block")
    ap.add_argument('--a0-early', action='store_true', help='a0 right after the R-wire CX list (q10, q28 still live as inputs; helpers q8, q11) instead of just before CX q13 q11')
    ap.add_argument('--retire-a4',action='store_true')
    args = ap.parse_args()
    W = args.workdir; W.mkdir(parents=True, exist_ok=True)
    orig = args.kmx.read_text().split('\n')
    P = json.loads(args.plan.read_text()); L = P['lines']; seg11 = json.loads(args.seg11.read_text())
    s11, e11 = seg11['start_line'] - 1, seg11['stop_line'] - 1
    s8, e13 = L['s8'] - 1, L['e13'] - 1
    pick, cls = sample()
    # the original functions (sampled)
    O = Run(orig, pick, cls)
    O.to_line(s11); a = O.sim.get('q11').copy(); O.to_line(e11); D11 = (O.sim.get('q11') ^ a) & O.sim.ones
    O.to_line(s8); a = O.sim.get('q8').copy(); O.to_line(L['e8'] - 1); F8 = (O.sim.get('q8') ^ a) & O.sim.ones
    O.to_line(L['s13'] - 1); a = O.sim.get('q13').copy(); O.to_line(e13); d13 = (O.sim.get('q13') ^ a) & O.sim.ones
    # reference point: just before the R un-frame (its control wire needs v9), i.e. the original "CX q18 q28" line
    if args.variant == 'b6':
        d13 = d13 ^ D11                      # q13 becomes exactly the original bit (its pre-state lacks the removed term)
        o_end = find_line(orig, 'CX q11 q28', find_line(orig, 'CCX q7 q20 q18', e13)) + 1
    else:
        o_end = P['pos_line'] - 1
        assert orig[o_end] == 'CX q18 q28'
    O.to_line(o_end); O_end = O.state()
    if args.retire_a4:
        O_end['q26']=O_end['q26']^O_end['q38'];O_end.pop('q38')
    # M1
    m = orig[:s11] + orig[e11:s8] + ['CX %s q18' % w for w in R_TERMS] + orig[e13:]
    h10 = find_line(m, 'HMR q10 b239', s11); h28 = find_line(m, 'HMR q28 b239', h10)
    pos0 = find_line(m, 'CX q13 q11', h28)
    early = s11 + (s8 - e11) + len(R_TERMS)        # line index right after the R-wire CX list
    retired_bit=None
    if args.retire_a4:
        assert args.variant=='b6' and args.a0_early
        import re
        retired_bit='b%d'%(max(int(x) for line in m for x in re.findall(r'\bb(\d+)\b',line))+1)
        m=m[:early]+['CX q38 q26','HMR q38 '+retired_bit]+m[early:]
        early+=2;pos0+=2
    if args.stage == 'a0':
        M = Run(m, pick, cls)
        at = early if args.a0_early else pos0
        M.to_line(at); S = M.state()
        t = M.table(S, {'q13', 'q8', 'q11', 'q25'}, {'q13': d13})
        name = ('tt_a0early.json' if args.a0_early else 'tt_a0.json') if args.variant == 'a4first' else 'tt_b6_a0.json'
        (W / name).write_text(json.dumps(t)); print(name, len(t['inputs']), 'inputs; clean wires', [w for w in M.allq if w not in S])
        return
    if args.a0_early:
        a0_body, k0 = program(json.loads(args.a0.read_text()), 'q13', ['q8', 'q11'], safe_bit(m, early))
        m = m[:early] + a0_body + m[early:]
        pos0 += len(a0_body)
        assert m[pos0] == 'CX q13 q11'
        a0_body = []
    else:
        a0_body, k0 = program(json.loads(args.a0.read_text()), 'q13', ['q10', 'q28', 'q8'], safe_bit(m, pos0))
        m = m[:pos0] + a0_body + m[pos0:]
    pos = find_line(m, 'CX q18 q28', pos0 + len(a0_body))
    assert m[pos - 1].startswith('SWAP')
    if args.stage == 'f8':
        M = Run(m, pick, cls); M.to_line(pos); S = M.state()
        assert 'q11' not in S, 'q11 must be clean before a4'
        t = M.table(S, {'q11', 'q25'}, {'q11': F8})
        (W / ('tt_f8.json' if args.variant == 'a4first' else 'tt_b6_f8.json')).write_text(json.dumps(t)); print('a4 table:', len(t['inputs']), 'inputs; clean wires', [w for w in M.allq if w not in S])
        return
    f8_body, k8 = program(json.loads(args.f8.read_text()), 'q11', ['q10', 'q28'], safe_bit(m, pos))
    m = m[:pos] + f8_body + m[pos:]
    if args.variant == 'b6':
        end = find_line(m, 'CX q11 q28', find_line(m, 'CCX q7 q20 q18', pos)) + 1
    else:
        end = pos + len(f8_body)
        assert m[end] == 'CX q18 q28'
    M = Run(m, pick, cls); M.to_line(end); S = M.state()
    diff = {}
    for w in sorted(set(S) | set(O_end), key=lambda q: int(q[1:])):
        d = (S.get(w, M.sim.zero) ^ O_end.get(w, M.sim.zero)) & M.sim.ones
        if d.any():
            diff[w] = 'v9' if np.array_equal(d, D11) else 'OTHER'
    print('wires that differ from the original at the end of the decoder:', diff)
    assert diff and all(v == 'v9' for v in diff.values()), 'differences are not exactly the missing v9 term'
    lacking = list(diff)
    if args.stage == 'v9':
        t = M.table(S, set(lacking) | {'q25'}, {'v9': D11})
        (W / ('tt_v9.json' if args.variant == 'a4first' else 'tt_b6_v9.json')).write_text(json.dumps(t)); (W / 'lacking.json').write_text(json.dumps(lacking))
        print('v9 table:', len(t['inputs']), 'inputs; clean wires', [w for w in M.allq if w not in S], '; lacking', lacking)
        return
    form9 = json.loads(args.v9.read_text())
    assert not (set(form9['inputs']) & set(lacking))
    tgt, others = lacking[0], lacking[1:]
    v9_body, k9 = program(form9, tgt, ['q10'] if args.variant == 'b6' else ['q10', 'q28'], safe_bit(m, end))
    v9_body = ['CX %s %s' % (tgt, w) for w in others] + v9_body + ['CX %s %s' % (tgt, w) for w in others]
    m = m[:end] + v9_body + m[end:]
    # The first cleanup output A4 was retired to lend its lane to the decoder.
    # Its sign is repaired only after all root outputs are available.
    if args.retire_a4:
        MR=Run(m,pick,cls);retire_line=find_line(m,'HMR q38 '+retired_bit,0)
        MR.to_line(retire_line);retired_truth=MR.sim.get('q38').copy()
        pay_at=end+len(v9_body)
        MR.to_line(pay_at);state=MR.state()
        wires=[w for w in sorted(state,key=lambda q:int(q[1:])) if w!='q25' and MR.classconst(state[w])]
        mons=[('1',)]+[(w,) for w in wires]+list(itertools.combinations(wires,2))
        def pack(v):return int.from_bytes(np.packbits(MR.bits(v),bitorder='little').tobytes(),'little')
        cols=[MR.sim.ones if mn==('1',) else state[mn[0]] if len(mn)==1 else state[mn[0]]&state[mn[1]] for mn in mons]
        solution=kmsim.solve_span([pack(v) for v in cols],pack(retired_truth));assert solution is not None,'A4 delayed phase is not quadratic'
        chosen=[mn for i,mn in enumerate(mons) if solution>>i&1]
        body=(['NEG if '+retired_bit] if ('1',) in chosen else [])+['PUSH_CONDITION if '+retired_bit]
        body += [('Z '+mn[0]) if len(mn)==1 else ('CZ %s %s'%mn) for mn in chosen if mn!=('1',)]
        body += ['POP_CONDITION']
        m=m[:pay_at]+body+m[pay_at:]
    # repair the three phase blocks
    M = Run(m, pick, cls)
    sampler_pos = np.arange(M.sim.n)
    def repair(hmr_text, start):
        i = find_line(m, hmr_text, start)
        wire, bit = hmr_text.split()[1], hmr_text.split()[2]
        M.to_line(i)
        f = M.sim.get(wire).copy()
        j = i + 1
        while m[j] == 'NEG if ' + bit or m[j] == 'PUSH_CONDITION if ' + bit:
            if m[j].startswith('NEG'):
                j += 1; continue
            k = j + 1
            while m[k] != 'POP_CONDITION':
                assert m[k].split()[0] in ('Z', 'CZ'), (k, m[k])
                k += 1
            j = k + 1
        S = M.state()
        wires = [w for w in sorted(S, key=lambda q: int(q[1:])) if w != wire and w != 'q25' and M.classconst(S[w])]
        mons = [('1',)] + [(w,) for w in wires] + list(itertools.combinations(wires, 2))
        def vec(mn):
            if mn == ('1',): return M.sim.ones
            return S[mn[0]] if len(mn) == 1 else (S[mn[0]] & S[mn[1]])
        def pack(v):
            return int.from_bytes(np.packbits(M.bits(v), bitorder='little').tobytes(), 'little')
        combo = kmsim.solve_span([pack(vec(mn)) for mn in mons], pack(f & M.sim.ones))
        assert combo is not None, 'debt of %s is not a quadratic form of the live wires' % wire
        chosen = [mons[x] for x in range(len(mons)) if combo >> x & 1]
        block = (['NEG if ' + bit] if ('1',) in chosen else []) + ['PUSH_CONDITION if ' + bit]
        block += [('Z ' + mn[0]) if len(mn) == 1 else ('CZ %s %s' % mn) for mn in chosen if mn != ('1',)]
        block.append('POP_CONDITION')
        return i, j, block
    edits = []
    for text, start in (('HMR q13 b260', s11), ('HMR q10 b239', s11), ('HMR q28 b239', h28 - 5)):
        i, j, block = repair(text, start)
        edits.append((i, j, block))
        print('repaired', text, ': old lines', j - i - 1, 'new lines', len(block))
    for i, j, block in sorted(edits, reverse=True):
        m = m[:i + 1] + block + m[j:]
    args.out.write_text('\n'.join(m))
    print(json.dumps(dict(a0=k0, a4=k8, v9=k9, lacking=lacking)))


if __name__ == '__main__':
    main()
