"""Retiming probe and builder for q20's target-only high-phase writes."""
from pathlib import Path
import argparse, hashlib, json, random, re
import numpy as np
import kickmix as km

W = Path('/workspaces/dfthc_work/sol_inv2')
M = 0

class GF:
    def __init__(self, cols=()):
        self.rows = {}
        for j, v in enumerate(cols):
            self.add(v, 1 << j)
    def add(self, v, mask):
        while v:
            p = v.bit_length() - 1
            if p not in self.rows:
                self.rows[p] = (v, mask)
                return None
            r, m = self.rows[p]
            v ^= r
            mask ^= m
        return mask
    def solve(self, v):
        mask = 0
        while v:
            p = v.bit_length() - 1
            if p not in self.rows:
                return None
            r, m = self.rows[p]
            v ^= r
            mask ^= m
        return mask

def qids(parts):
    return [int(x[1:]) for x in parts if re.fullmatch(r'q\d+', x)]

def simulate(lines, stop, count, seed):
    rng = np.random.default_rng(seed)
    xs = np.unique(np.r_[np.arange(1,2049,dtype=np.int64),
       [2**k+d for k in range(2,22) for d in (-1,0,1)],
       rng.integers(1,3133453,count,dtype=np.int64)])
    global M
    M = (1 << len(xs)) - 1
    pack = lambda x: int.from_bytes(np.packbits(np.asarray(x,dtype=np.uint8),bitorder='little').tobytes(),'little')
    q = [pack((xs>>j)&1) if j<22 else 0 for j in range(62)]
    bits={}; stack=[M]; r=random.Random(seed+919)
    for n,line in enumerate(lines,1):
        if n>stop: break
        p=line.split()
        if not p: continue
        op=p[0]; cond=stack[-1]
        if 'if' in p: cond &= bits.get(int(p[-1][1:]),0)
        ids=qids(p)
        if op=='PUSH_CONDITION': stack.append(cond)
        elif op=='POP_CONDITION': stack.pop()
        elif op=='X': q[ids[0]] ^= cond
        elif op=='CX': q[ids[1]] ^= q[ids[0]] & cond
        elif op=='CCX': q[ids[2]] ^= q[ids[0]] & q[ids[1]] & cond
        elif op in ('SWAP','CSWAP'):
            u,v=ids[-2:]; d=(q[u]^q[v])&cond
            if op=='CSWAP': d &= q[ids[0]]
            q[u]^=d; q[v]^=d
        elif op in ('R','HMR'):
            if op=='HMR':
                b=int(p[2][1:]); bits[b]=(bits.get(b,0)&(M^cond))^(r.getrandbits(len(xs))&cond)
            q[ids[0]] &= M^cond
        elif op=='BIT_INVERT':
            b=int(p[1][1:]); bits[b]=bits.get(b,0)^cond
        elif op=='BIT_STORE0':
            b=int(p[1][1:]); bits[b]=bits.get(b,0)&(M^cond)
        elif op in ('BIT_SET1','BIT_STORE1'):
            b=int(p[1][1:]); bits[b]=bits.get(b,0)|cond
        elif op not in ('NEG','Z','CZ','CCZ','Z_POW','INFO_TAG','REGISTER','APPEND_TO_REGISTER'):
            raise ValueError((n,line))
    return q,xs

def fit_quadratic(target_value, q, target, mask):
    n=len(q); active=[j for j,v in enumerate(q) if j!=target and v]
    labels=[('c',None)]+[('l',j) for j in range(n)]
    gf=GF([mask]+[q[j] if j!=target else 0 for j in range(n)])
    coeff=gf.solve(target_value)
    if coeff is None:
        from itertools import combinations
        for i,j in combinations(active,2):
            gf.add(q[i]&q[j],1<<len(labels)); labels.append(('p',(i,j)))
        coeff=gf.solve(target_value)
    if coeff is None: raise RuntimeError('target not quadratic in sampled surviving wires')
    const=bool(coeff&1)
    linear={x[1] for k,x in enumerate(labels) if k and x[0]=='l' and coeff>>k&1}
    edges={tuple(x[1]) for k,x in enumerate(labels) if k and x[0]=='p' and coeff>>k&1}
    factors=[]
    while edges:
        u,v=min(edges)
        nb={j:set() for j in range(n)}
        for i,j in edges: nb[i].add(j); nb[j].add(i)
        aa={u}|nb[v]; bb={v}|nb[u]; prod=set()
        for i in aa:
            for j in bb:
                if i==j: continue
                e=(min(i,j),max(i,j))
                if e in prod: prod.remove(e)
                else: prod.add(e)
        edges.symmetric_difference_update(prod)
        for j in aa&bb:
            if j in linear: linear.remove(j)
            else: linear.add(j)
        if any(u in e or v in e for e in edges): raise AssertionError('bad quadratic pivot')
        factors.append((aa,bb))
    def value():
        z=mask if const else 0
        for j in linear: z ^= q[j]
        for aa,bb in factors:
            a=0;b=0
            for j in aa:a^=q[j]
            for j in bb:b^=q[j]
            z ^= a&b
        return z
    if value()!=target_value: raise AssertionError('factorization does not match sample')
    return dict(constant=const,linear=sorted(linear),factors=factors)

def synth(target, formula, q, mask):
    out=[]
    def emit(op,*ids):
        out.append(' '.join([op]+[f'q{j}' for j in ids]))
        if op=='X':q[ids[0]]^=mask
        elif op=='CX':q[ids[1]]^=q[ids[0]]
        elif op=='CCX':q[ids[2]]^=q[ids[0]]&q[ids[1]]
    def and_into(a_set,b_set):
        gf=GF([mask]+[q[j] if j!=target else 0 for j in range(len(q))])
        a=0;b=0
        for j in a_set:a^=q[j]
        for j in b_set:b^=q[j]
        am=gf.solve(a);bm=gf.solve(b)
        if am is None or bm is None:raise AssertionError('factor not in current affine span')
        aa=am>>1; pa=next(j for j in range(len(q)) if j!=target and aa>>j&1)
        prea=[j for j in range(len(q)) if j not in (pa,target) and aa>>j&1]
        for j in prea:emit('CX',j,pa)
        bb=bm>>1
        if bb>>pa&1:bb^=aa^(1<<pa)
        pb=next(j for j in range(len(q)) if j not in (pa,target) and bb>>j&1)
        preb=[j for j in range(len(q)) if j not in (pb,pa,target) and bb>>j&1]
        for j in preb:emit('CX',j,pb)
        flip_a=q[pa]!=a
        if flip_a:
            if q[pa]!=(a^mask):raise AssertionError('pivot A mismatch')
            emit('X',pa)
        flip_b=q[pb]!=b
        if flip_b:
            if q[pb]!=(b^mask):raise AssertionError('pivot B mismatch')
            emit('X',pb)
        emit('CCX',pa,pb,target)
        if flip_b:emit('X',pb)
        if flip_a:emit('X',pa)
        for j in reversed(preb):emit('CX',j,pb)
        for j in reversed(prea):emit('CX',j,pa)
    for aa,bb in formula['factors']:and_into(aa,bb)
    if formula['constant']:emit('X',target)
    for j in formula['linear']:emit('CX',j,target)
    return out

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',default='out/analysis/lead_13b5bf7a.kmx')
    p.add_argument('--name',default='lead_13b5bf7a_q20_retime_v1')
    p.add_argument('--samples',type=int,default=32768);p.add_argument('--seed',type=int,default=9182)
    a=p.parse_args();src=W/a.source; lines=src.read_text().splitlines()
    begin=next(i for i,l in enumerate(lines,1) if l=='HMR q20 b7903')
    end=next(i for i,l in enumerate(lines,1) if l=='HMR q25 b7904')
    q,xs=simulate(lines,end,a.samples,a.seed); wanted=q[20]; q[20]=0; mask=M
    formula=fit_quadratic(wanted,q,20,mask); code=synth(20,formula,q,mask)
    if q[20]!=wanted:raise AssertionError('synthesized q20 does not match trajectories')
    removed=[]; output=[]
    for n,line in enumerate(lines,1):
        parts=line.split();op=parts[0] if parts else '';ids=qids(parts)
        if begin<n<end and 20 in ids:
            if op in ('CX','CCX') and ids[-1]==20:removed.append([n,line]);continue
            if op=='R' and ids==[20]:
                output.append(line)
                continue
            raise AssertionError(('q20 not target-only',n,line))
        output.append(line)
        if n==end:output.extend(code)
    assert sum(line.startswith('CCX ') for _,line in removed)==4
    c=km.Circuit('\n'.join(output));dest=W/'out/candidates'/a.name;dest.mkdir(exist_ok=False)
    c.to_file(str(dest/'invsqrt.kmb'),format='kmb');c.to_file(str(dest/'invsqrt.kmx'),format='kmx')
    sha=hashlib.sha256((dest/'invsqrt.kmb').read_bytes()).hexdigest()
    ands=sum(l.startswith('CCX ') for l in code)
    meta=dict(evidence='estimate',source=a.source,samples=len(xs),seed=a.seed,
      start_line=begin,insert_after_line=end,removed_writes=removed,removed_ccx=4,
      added_ccx=ands,net_mean_toffoli_estimate=ands-4,
      added_cx=sum(l.startswith('CX ') for l in code),added_x=sum(l.startswith('X ') for l in code),
      constant=formula['constant'],linear=formula['linear'],
      factors=[dict(a=sorted(x),b=sorted(y)) for x,y in formula['factors']],
      sha256=sha,qubits=c.num_qubits)
    (dest/'parameters.json').write_text(json.dumps(meta,indent=2))
    (dest/'PROVENANCE.md').write_text(
      'Built from '+a.source+' with out/tools/retime_lead_13b5_q20.py. '
      'Four target-only q20 CCXs and the associated CX target writes were delayed '
      'until after HMR q25 b7904. The boundary q20 function was fitted and '
      'synthesized on sampled trajectories; the full exact audit is required. '
      f'KMB SHA-256 {sha}; replacement CCXs {ands}, net estimated Toffoli change {ands-4:+d}.\\n')
    print(json.dumps(meta,indent=2))

if __name__=='__main__':main()

