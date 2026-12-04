"""Share exact nonlinear controls across an entire complete Kickmix circuit."""
from bisect import bisect_left
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys

import kickmix as km

HERE=Path(__file__).resolve().parent
WROOT=HERE.parent
WIRE=re.compile(r'^q(\d+)$')


class Algebra:
    def __init__(self):
        self.next=1
        self.terms={}

    def fresh(self):
        self.next+=1
        return 1<<(self.next-1)

    def mul(self,x,y):
        a,b=x&~1,y&~1
        linear=(a if y&1 else 0)^(b if x&1 else 0)^((x&y)&1)
        if not a or not b:
            return linear
        if a==b:
            return linear^a
        u,v,_=sorted((a,b,a^b))
        key=(u,v)
        if key not in self.terms:
            self.terms[key]=self.fresh()
        return (self.terms[key] ^ linear ^ (u if a!=v and b!=v else 0)
                ^ (v if a!=u and b!=u else 0))


def solve(v,pairs):
    basis={}
    for m,tag in pairs:
        while m and m.bit_length() in basis:
            x,j=basis[m.bit_length()]
            m^=x;tag^=j
        if m:
            basis[m.bit_length()]=m,tag
    s=0
    while v and v.bit_length() in basis:
        x,j=basis[v.bit_length()]
        v^=x;s^=j
    return None if v else s


def prepare(lines,width):
    alg=Algebra()
    qs=[alg.fresh() if i<22 else 0 for i in range(width)]
    bs=defaultdict(int)
    stack=[1];uses=[[] for _ in qs];events=[];direct={}
    for i,line in enumerate(lines):
        parts=line.split()
        if not parts:
            continue
        op=parts[0]
        q=[int(t[1:]) for t in parts if WIRE.match(t)]
        for w in q:uses[w].append(i)
        explicit=parts[-1] if len(parts)>2 and parts[-2]=='if' else None
        guard=alg.mul(stack[-1], bs[explicit]) if explicit else stack[-1]
        if op=='PUSH_CONDITION':
            stack.append(guard);continue
        if op=='POP_CONDITION':
            stack.pop();continue
        if op=='X':qs[q[0]]^=guard
        elif op=='CX':qs[q[1]]^=alg.mul(guard,qs[q[0]])
        elif op=='SWAP':
            a,b=q;d=alg.mul(guard,qs[a]^qs[b]);qs[a]^=d;qs[b]^=d
        elif op=='HMR':
            w=q[0];qs[w]^=alg.mul(guard,qs[w])
            dest=parts[2]
            bs[dest]^=alg.mul(guard,bs[dest]^alg.fresh())
        elif op in ('BIT_STORE0','BIT_STORE1','BIT_INVERT'):
            dest=parts[1]
            bs[dest]^=guard if op=='BIT_INVERT' else alg.mul(guard,bs[dest]^int(op=='BIT_STORE1'))
        elif op in ('CCX','CSWAP','CCZ'):
            a,b,t=q
            orientations=[((a,), (b,), (t,))]
            if op=='CSWAP':orientations=[((a,), (b,t), (b,t))]
            if op=='CCZ':orientations.extend([((a,),(t,),(b,)),((b,),(t,),(a,))])
            for A,B,T in orientations:
                x=qs[A[0]];y=qs[B[0]]^(qs[B[1]] if len(B)>1 else 0)
                f=alg.mul(x,y)
                allowed=set(range(width))-(set(T) if op!='CCZ' else set())
                pairs=[(1,1<<width)]+[(qs[w],1<<w) for w in sorted(allowed)]
                sol=solve(f,pairs)
                if sol is not None and i not in direct:
                    direct[i]=dict(row=i,op=op,A=A,B=B,T=T,mask=sol,suffix=(' if '+explicit) if explicit else '')
                if guard==1 and x&~1 and y&~1 and (x^y)&~1:
                    u,v,_=sorted((x&~1,y&~1,(x^y)&~1))
                    events.append((i,op,A,B,T,x,y,f,(u,v),tuple(j for j,s in enumerate(qs) if s==0)))
            if op!='CCZ':
                delta=alg.mul(guard,f)
                for w in orientations[0][2]:qs[w]^=delta
    return direct,events,uses


def parity_modification(op,T,mask,width,suffix=''):
    gate='CZ' if op=='CCZ' else 'CX'
    out=[]
    for dst in T:
        for w in range(width):
            if mask>>w&1:
                if w==dst:
                    if op!='CCZ':raise ValueError('self-referential data update')
                    out.append(f'Z q{dst}'+suffix)
                else:out.append(f'{gate} q{w} q{dst}'+suffix)
        if mask>>width&1:
            out.append(('Z' if op=='CCZ' else 'X')+f' q{dst}'+suffix)
    return out


def controls(event):
    _,_,A,B,*_=event
    return A[0],B[0],([f'CX q{B[1]} q{B[0]}'] if len(B)>1 else [])


def cache_options(events,direct,uses,width,extra):
    groups=defaultdict(list)
    for e in events:
        if e[0] not in direct:groups[e[8]].append(e)
    options=[]
    for group in groups.values():
        for start,first in enumerate(group):
            for end in range(start+1,len(group)):
                last=group[end];lo=first[0];hi=last[0]
                if lo==hi:continue
                a,b,frame=controls(last)
                reb=solve(first[7]^last[7],[(1,4),(last[5],1),(last[6],2)])
                if reb is None:continue
                slots=[]
                for w in first[9]:
                    if w in first[2]+first[3]+first[4]+last[2]+last[3]+last[4]:
                        continue
                    ix=bisect_left(uses[w],lo)
                    if ix==len(uses[w]) or uses[w][ix]>hi:slots.append(w)
                if extra:slots.append(width)
                if slots:
                    es=group[start:end+1]
                    options.append((len(set(e[0] for e in es))-1,lo,hi,slots,es))
    return options


def select(options,mode):
    chosen=[];occupied=defaultdict(list);taken=set()
    def priority(o):
        gain,lo,hi,slots,es=o
        if mode=='length':return (-(gain/(hi-lo+5)), -gain,lo)
        return (-gain,hi-lo,lo)
    for gain,lo,hi,slots,es in sorted(options,key=priority):
        if not gain or any(e[0] in taken for e in es):continue
        live=[w for w in slots if all(b<lo or a>hi for a,b in occupied[w])]
        if not live:continue
        w=live[0];chosen.append((w,es));occupied[w].append((lo,hi));taken.update(e[0] for e in es)
    return chosen


def compile_mutations(src,width,extra,mode):
    lines=src.read_text().splitlines()
    direct,events,uses=prepare(lines,width)
    options=cache_options(events,direct,uses,width,extra)
    chosen=select(options,mode)
    cbase=1+max(int(m) for m in re.findall(r'\bb(\d+)\b',src.read_text()))
    repl={r:parity_modification(v['op'],v['T'],v['mask'],width,v['suffix']) for r,v in direct.items()}
    prest=defaultdict(list);post=defaultdict(list)
    info=[]
    for j,(w,es) in enumerate(chosen):
        first,last=es[0],es[-1]
        a,b,frame=controls(first)
        prest[first[0]]+=frame+[f'CCX q{a} q{b} q{w}']+frame
        for e in es:
            row,op,A,B,T,x,y,f,*_=e
            m=solve(f^first[7],[(1,4),(x,1),(y,2)])
            assert m is not None
            mask=(1<<w)^((1<<(width+1)) if m&4 else 0)
            if m&1:
                for z in A:mask^=1<<z
            if m&2:
                for z in B:mask^=1<<z
            if op=='CSWAP' and m&2:
                # Store B0 xor B1 on B0 so the two-target update reads it once.
                u,v=B;mask^=(1<<v)
                out=[f'CX q{v} q{u}']
                out+=parity_modification('CCX',(v,),mask,width+1)
                out.append(f'CX q{v} q{u}');repl[row]=out
            else:repl[row]=parity_modification(op,T,mask,width+1)
        a,b,frame=controls(last)
        m=solve(first[7]^last[7],[(1,4),(last[5],1),(last[6],2)])
        bit=cbase+j;suffix=f' if b{bit}'
        erase=[f'HMR q{w} b{bit}']+frame+[f'CZ q{a} q{b}'+suffix]
        if m&1:erase+=[f'Z q{a}'+suffix]
        if m&2:erase+=[f'Z q{b}'+suffix]
        if m&4:erase+=['NEG'+suffix]
        post[last[0]]+=erase+frame
        info.append(dict(rows=[e[0] for e in es],workspace=w))
    text='\n'.join(s for i,g in enumerate(lines) for s in prest[i]+repl.get(i,[g])+post[i])+'\n'
    return text,dict(parent=src.parent.name,width_budget=width+extra,
                     direct_eliminations=len(direct),cache_candidates=len(options),
                     cache_static_savings=sum(len(es)-1 for _,es in chosen),
                     direct_rows=list(direct),cache_groups=info,selector=mode)


if __name__=='__main__':
    parent,tag,width,extra,mode=sys.argv[1:]
    src=WROOT/parent/'invsqrt.kmx'
    text,info=compile_mutations(src,int(width),int(extra),mode)
    out=HERE/tag;out.mkdir(exist_ok=True)
    (out/'invsqrt.kmx').write_text(text)
    circ=km.Circuit(text)
    circ.to_file(str(out/'invsqrt.kmb'),format='kmb')
    info['width']=circ.num_qubits
    info['sha256']=hashlib.sha256((out/'invsqrt.kmb').read_bytes()).hexdigest()
    (out/'generation.json').write_text(json.dumps(info,indent=1)+'\n')
    print({k:t for k,t in info.items() if k not in ('direct_rows','cache_groups')},flush=True)
