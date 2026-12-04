"""Prove product relations exactly on arbitrary window-entry quantum states.

This is a sufficient symbolic proof, never a sampling test. Separate audit_idle
checks globally proven-zero cache starts and every intervening literal touch.
"""
import argparse, hashlib, json, re, time
from pathlib import Path
from exact_affine import Exact, corrected

def main():
    ap=argparse.ArgumentParser();ap.add_argument('base');ap.add_argument('plan');ap.add_argument('out')
    ap.add_argument('--start',type=int,default=46497682);ap.add_argument('--sat',action='store_true');ap.add_argument('--constants');a=ap.parse_args()
    plan=json.loads(Path(a.plan).read_text());rs=plan['routes'];todo={};last=max(r['last']['line'] for r in rs)
    for i,r in enumerate(rs):
        for kind in ('first','last'):todo.setdefault(r[kind]['line'],[]).append((i,kind,r[kind]))
    ex=Exact();q=[ex.fresh() for _ in range(892)];b={};stack=[];cond=1;values={};rows=[];t0=time.monotonic()
    if a.constants:
        for k,v in json.loads(Path(a.constants).read_text()).items():q[int(k)]=v
    def bit(i):
        if i not in b:b[i]=ex.fresh()
        return b[i]
    for ln,line in enumerate(open(a.base),1):
        if ln<a.start:continue
        if ln>last:break
        toks=line.split();op=toks[0]
        if op in ('REGISTER','APPEND_TO_REGISTER','INFO_TAG'):continue
        qq=[int(s[1:]) for s in toks[1:] if s.startswith('q')]
        ib=next((int(s[1:]) for s in toks[1:] if s.startswith('b')),None)
        ifb=int(toks[toks.index('if')+1][1:]) if 'if' in toks else None
        c=ex.mul(cond,bit(ifb)) if ifb is not None else cond
        for i,kind,e in todo.get(ln,[]):
            assert not stack and 'if' not in toks and op==e['op'],(ln,line)
            assert set(qq)=={e[k] for k in ('a','b','t')}
            v=corrected(ex,q,e)
            if kind=='first':values[i]=(v,q[e['a']],q[e['b']])
            else:
                d=values[i][0]^v
                row={'route':i,'first':rs[i]['first']['line'],'last':ln,
                     'equal':not d,'difference_terms':d.bit_count(),
                     'factor_differences':[(values[i][1]^q[e['a']]).bit_count(),(values[i][2]^q[e['b']]).bit_count()],
                     'cross_factor_differences':[(values[i][1]^q[e['b']]).bit_count(),(values[i][2]^q[e['a']]).bit_count()],
                     'small_factor_terms':[[j for j in range(ex.n+1) if (d0>>j)&1] if d0.bit_count()<5 else None for d0 in (values[i][1]^q[e['a']],values[i][2]^q[e['b']])]}
                if d and a.sat:
                    from sat_proof import prove_zero
                    row['sat']=prove_zero(ex,d);row['equal']=row['sat']['unsat']
                rows.append(row)
        if op=='X':q[qq[0]]^=c
        elif op=='CX':q[qq[1]]^=ex.mul(q[qq[0]],c)
        elif op=='CCX':q[qq[2]]^=ex.mul(ex.mul(q[qq[0]],q[qq[1]]),c)
        elif op in ('SWAP','CSWAP'):
            u,v=qq[-2:];cc=ex.mul(c,q[qq[0]]) if op=='CSWAP' else c
            d=ex.mul(q[u]^q[v],cc);q[u]^=d;q[v]^=d
        elif op in ('R','HMR'):
            q[qq[0]]^=ex.mul(q[qq[0]],c)
            if op=='HMR':b[ib]=bit(ib)^ex.mul(bit(ib)^ex.fresh(),c)
        elif op=='BIT_INVERT':b[ib]=bit(ib)^c
        elif op in ('BIT_STORE0','BIT_STORE1'):b[ib]=bit(ib)^ex.mul(bit(ib)^(op=='BIT_STORE1'),c)
        elif op=='PUSH_CONDITION':stack.append(cond);cond=c
        elif op=='POP_CONDITION':cond=stack.pop()
        elif op not in ('CZ','CCZ','Z','NEG'):raise ValueError((ln,line))
    result={'status':'PASS' if len(rows)==len(rs) and all(r['equal'] for r in rows) else 'UNPROVED',
            'method':'exact affine integers with exact GL(2,2) product-atom keys',
            'scope':'the globally proved entry constants, arbitrary other quantum/classical entry values, every HMR outcome',
            'entry_constants_file':a.constants,
            'entry_constants_sha256':hashlib.sha256(Path(a.constants).read_bytes()).hexdigest() if a.constants else None,
            'start_line':a.start,'last_line':last,'atoms':len(ex.atoms),'variables':ex.n,
            'seconds':time.monotonic()-t0,'routes':rows}
    Path(a.out).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':main()
