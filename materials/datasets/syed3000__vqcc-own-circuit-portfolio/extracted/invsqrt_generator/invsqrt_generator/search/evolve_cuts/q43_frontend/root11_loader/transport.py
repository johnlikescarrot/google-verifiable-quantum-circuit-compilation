"""Synthesize reversible changes of chart on a complete, six-bit address domain."""
import random
from functools import reduce
from operator import xor
from itertools import combinations
from pathlib import Path
import json
FULL=(1<<64)-1
ADDR=[sum(((i>>b)&1)<<i for i in range(64))for b in range(6)]
def columns(table,n):return [sum(int((int(v)>>j)&1)<<i for i,v in enumerate(table))for j in range(n)]
def parity(vals,mask):return reduce(xor,(v for j,v in enumerate(vals)if (mask>>j)&1),0)
def linear(vals,target):
    bas={}
    for i,v in enumerate(vals):
        coeff=1<<i
        while v:
            k=v.bit_length()
            if k not in bas:bas[k]=v,coeff;break
            p,q=bas[k];v^=p;coeff^=q
    result=0
    while target:
        if target.bit_length() not in bas:return None
        p,c=bas[target.bit_length()];target^=p;result^=c
    return result
def search(gen,val,seed):
    rng=random.Random(seed)
    for rank,tries in [(0,1),(1,1),(2,40),(3,120),(4,180),(5,280),(6,360),(7,500),(8,500)]:
      for attempt in range(tries):
        n=len(gen);factors=[rng.randrange(1,1<<(n-1))<<1 for _ in range(rank)]
        terms=gen.copy()
        for m in factors:
            v=parity(gen,m);terms.extend(v&x for x in gen[1:])
        mask=linear(terms,val)
        if mask is None:continue
        affine=mask&((1<<n)-1);mask>>=n;p=[]
        for f in factors:
            g=(mask&((1<<(n-1))-1))<<1;mask>>=n-1
            if g:p.append((f,g))
        assert parity(gen,affine)^reduce(xor,(parity(gen,a)&parity(gen,b)for a,b in p),0)==val
        return affine,p
    raise ValueError('no low-product realization in live chart')
def form(mask,ws,dest):
    return ([f'X q{dest}']if mask&1 else [])+[f'CX q{w} q{dest}'for j,w in enumerate(ws,1)if mask>>j&1]
def product(f,g,ws,t):
    # Put the two affine rows into two distinct source wires, then undo their Clifford coordinates.
    x=f>>1;y=g>>1
    if x==y:
        if (f^g)&1:return []
        return form(f,ws,t)
    if not x:return form(g,ws,t)if f&1 else []
    if not y:return form(f,ws,t)if g&1 else []
    a=(x&-x).bit_length()-1
    prep=form(f^(2<<a),ws,ws[a]);z=g
    if y>>a&1:z^=f^(2<<a)
    coeff=z>>1&~(1<<a);bi=(coeff&-coeff).bit_length()-1
    assert bi>=0
    prep+=form(z^(2<<bi),ws,ws[bi])
    return prep+[f'CCX q{ws[a]} q{ws[bi]} q{t}']+prep[::-1]
def transition(address,bank,old,new,tag='transform',scratch=()):
    old0=list(old)
    for seed in range(32):
        try:return attempt(address,bank,old0,new,scratch,seed)
        except ValueError:pass
    raise ValueError(('no transition',tag))
def attempt(address,bank,old,new,scratch,seed):
    rng=random.Random(900036+seed);hs=[];pre=[];post=[]
    for j,w in enumerate(scratch):
        ws=address+list(scratch[:j]);gen=[FULL]+ADDR+hs;f=rng.randrange(1,1<<len(ws))<<1;g=rng.randrange(1,1<<len(ws))<<1
        ops=product(f,g,ws,w);pre+=ops;post=ops[::-1]+post;hs.append(parity(gen,f)&parity(gen,g))

    assert len(old)==len(bank)==len(new)
    old=old[:];result=[];schedule=[]
    for j,tgt in enumerate(bank):
        if old[j]==new[j]:continue
        use=[i for i in range(len(bank))if i!=j]
        vals=[FULL]+ADDR+hs+[old[k]for k in use]
        ws=address+list(scratch)+[bank[k]for k in use]
        v=old[j]^new[j]
        if linear(vals+[x&y for x,y in combinations(vals,2)],v) is None:raise ValueError('incomplete quadratic chart')
        a,p=search(vals,v,j+33137)
        result+=form(a,ws,tgt)
        for c,d in p:result+=product(c,d,ws,tgt)
        schedule.append([j,len(p)]);old[j]=new[j]
    return pre+result+post,schedule

if __name__=='__main__':
    import numpy as np
    top=Path(__file__).resolve().parents[2];z=np.load(top/'q43_campaign/root11_64_chart.npz');T=z['table']
    S=T[:,1]|((T[:,2]!=0).astype(int)<<8);A=T[:,0]+1-(T[:,2]!=0).astype(int)-256
    aa=list(range(6));bb=list(range(6,15))
    f,s=transition(aa,bb,columns(S,9),columns(A&511,9),scratch=[15,16,17])
    print('flat forward',sum(y for x,y in s),s,flush=True)

def source_loader(address,bank,values,available):
    prep=[];post=[];facts={w:f for w,f in zip(address,ADDR)}
    # All eight non-linear monomials from two three-bit inputs fit when a later zero output is borrowed.
    held=list(available[:8])+[w for w in bank[::-1] if w not in available][:max(0,8-len(available))]
    assert len(held)==8
    nodes=[]
    for o,x in enumerate((address[:3],address[3:])):
        a,b,c=x;wr=held[4*o:4*o+4]
        for tgt,aa,bb in [(wr[0],a,b),(wr[1],a,c),(wr[2],b,c),(wr[3],wr[0],c)]:
            prep.append(f'CCX q{aa} q{bb} q{tgt}');facts[tgt]=facts[aa]&facts[bb]
            nodes.append((aa,bb,tgt))
    active=list(address)+held.copy()
    for j,tgt in enumerate(bank):
        remaining=[w for w in active if w!=tgt]
        ar=[FULL]+[facts[w]for w in remaining];f,p=search(ar,values[j]^facts.get(tgt,0),39211+j)
        prep+=form(f,remaining,tgt)
        for a,b in p:prep+=product(a,b,remaining,tgt)
        facts[tgt]=values[j]
        if tgt not in active:active.append(tgt)
    for a,b,t in reversed(nodes):
        if t in bank:continue
        assert a not in bank and b not in bank
        prep += [f'HMR q{t} b56',f'CZ q{a} q{b} if b56']
    return prep
