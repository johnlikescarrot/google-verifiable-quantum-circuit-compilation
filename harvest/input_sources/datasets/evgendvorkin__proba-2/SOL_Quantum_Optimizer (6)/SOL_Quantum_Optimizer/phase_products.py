"""Exact unconditional CCZ phase-product factoring over GF(2).
For shared controls a,b, phases (-1)^(abc) (-1)^(abd) = (-1)^(ab(c xor d)).
Only move through gates whose read/write dependencies prove commutation.
Measurement, reset and classical conditions are barriers. No seed/hash search.
"""
import argparse,json
from pathlib import Path
from itertools import product
from local_products import parse,commute

def optimize(lines,window=128):
    lines=list(lines);moves=[];i=0
    while i<len(lines):
        a=parse(lines[i]);found=False
        if a and a[0]=='CCZ' and len(set(a[1]))==3:
            A=set(a[1])
            for j in range(i+1,min(len(lines),i+window+1)):
                b=parse(lines[j])
                if b is None:break
                if b[0]=='CCZ' and len(set(b[1]))==3:
                    B=set(b[1]);shared=A&B
                    if len(shared)>=2:
                        if len(shared)==3:new=[]
                        else:
                            c=next(iter(A-shared));d=next(iter(B-shared));u,v=sorted(shared)
                            new=[f'CX q{c} q{d}',f'CCZ q{u} q{v} q{d}',f'CX q{c} q{d}']
                        moves.append({'index':i,'partner':j,'before':[lines[i],lines[j]],'after':new});lines[i:j+1]=lines[i+1:j]+new;found=True;break
                if not commute(a,b):break
        if not found:i+=1
    return lines,moves

def selftest():
    for a,b,c,d in product(range(2),repeat=4):
        assert ((a&b&c)^(a&b&d))==(a&b&(c^d))
    for lines,n in [(['CCZ q0 q1 q2','CCZ q0 q1 q3'],1),(['CCZ q0 q1 q2','CCZ q2 q1 q0'],1),(['CCZ q0 q1 q2','CX q3 q1','CCZ q0 q1 q3'],0),(['CCZ q0 q1 q2','HMR q4 b0','CCZ q0 q1 q3'],0),(['CCZ q0 q1 q2','CX q0 q4','CCZ q0 q1 q3'],1),(['CCZ q0 q1 q2 if b1','CCZ q0 q1 q3 if b1'],0)]:
        assert len(optimize(lines)[1])==n

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',nargs='?');p.add_argument('output',nargs='?');a=p.parse_args();selftest()
    if a.input:
        if not a.output:p.error('output required')
        src=Path(a.input).read_text().splitlines();dst,moves=optimize(src);Path(a.output).write_text('\n'.join(dst)+'\n');print(json.dumps({'rewrites':moves,'before':len(src),'after':len(dst)},indent=2))
    else:print('PASS phase-product identities and barrier regression tests')
