"""Exact CCX fanout factoring, including stable single-bit guards.
For a common product p=ab, (u,v)->(u^p,v^p) is CX(u,v), CCX(a,b,u), CX(u,v).
Do not cross measurement, reset, or classical-scope operations. Guarded pairs must
have exactly the same guard. Only commute across proven read/write-independent gates.
"""
import argparse,json,re
from pathlib import Path
from itertools import product
from local_products import parse as plain_parse,commute

def parse(line):
    parts=line.split(' if ')
    if len(parts)>2 or (len(parts)==2 and not re.fullmatch(r'b\d+',parts[1])):return None
    gate=plain_parse(parts[0]);return (gate,parts[1] if len(parts)==2 else '') if gate else None

def optimize(lines,window=256):
    lines=list(lines);moves=[];i=0
    while i<len(lines):
        p=parse(lines[i]);found=False
        if p and p[0][0]=='CCX' and len(set(p[0][1]))==3:
            a,guard=p;controls=set(a[1][:-1]);u=a[1][-1]
            for j in range(i+1,min(len(lines),i+window+1)):
                q=parse(lines[j])
                if not q:break
                b,g=q
                if b[0]=='CCX' and g==guard and set(b[1][:-1])==controls and len(set(b[1]))==3:
                    v=b[1][-1];suffix=' if '+guard if guard else ''
                    new=[] if u==v else [f'CX q{u} q{v}'+suffix,lines[i],f'CX q{u} q{v}'+suffix]
                    moves.append(dict(index=i,partner=j,before=[lines[i],lines[j]],after=new));lines[i:j+1]=lines[i+1:j]+new;found=True;break
                if not commute(a,b):break
        if not found:i+=1
    return lines,moves

def selftest():
    for a,b,u,v,g in product(range(2),repeat=5):
        p=a&b&g; U=u^p;V=v^p;w=v^(u&g);z=u^p;w^=z&g;assert (z,w)==(U,V)
    cases=[(['CCX q0 q1 q2','CCX q1 q0 q3'],1),(['CCX q0 q1 q2 if b0','CCX q1 q0 q3 if b0'],1),(['CCX q0 q1 q2 if b0','CCX q1 q0 q3 if b1'],0),(['CCX q0 q1 q2','HMR q4 b0','CCX q1 q0 q3'],0),(['CCX q0 q1 q2','CX q2 q0','CCX q1 q0 q3'],0),(['CCX q0 q1 q2','X q4','CCX q1 q0 q3'],1),(['CCX q0 q1 q2','CCX q1 q0 q2'],1),(['CCX q0 q1 q2 if b0','BIT_INVERT b0','CCX q1 q0 q3 if b0'],0)]
    for x,n in cases:assert len(optimize(x)[1])==n,(x,n)

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('input',nargs='?');a.add_argument('output',nargs='?');args=a.parse_args();selftest()
    if args.input:
        if not args.output:a.error('output required')
        x=Path(args.input).read_text().splitlines();y,m=optimize(x);Path(args.output).write_text('\n'.join(y)+'\n');print(json.dumps(m,indent=2))
    else:print('PASS 32 exhaustive assignments and 8 regression cases')
