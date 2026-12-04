"""Exact local CCX product factoring for unconditional Kickmix text gates.
Only cross gates proven to commute; measurement, classical control and resets
are barriers. Algebra: ac XOR bc = (a XOR b)c, using two surrounding CX.
"""
import argparse,json
from pathlib import Path

def parse(line):
    t=line.split()
    if not t or 'if' in t or t[0] not in ('X','CX','CCX','Z','CZ','CCZ','Z_POW','NEG'):return None
    name=t[0];q=tuple(int(a[1:]) for a in t[1:] if a.startswith('q'))
    if name in ('X','CX','CCX'):
        return name,q,set(q[:-1]),{q[-1]}
    return name,q,set(q),set()

def commute(a,b):
    return a is not None and b is not None and not (a[3]&b[2] or b[3]&a[2])

def optimize(lines,window=128):
    lines=list(lines);moves=[];i=0
    while i<len(lines):
        a=parse(lines[i]);found=False
        if a is not None and a[0]=='CCX':
            A=set(a[1][:-1]);t=a[1][-1]
            for j in range(i+1,min(len(lines),i+window+1)):
                b=parse(lines[j]);
                if b is None:break
                if b[0]=='CCX' and b[1][-1]==t:
                    B=set(b[1][:-1]);shared=A&B
                    if len(shared)==2 or len(shared)==1:
                        if len(shared)==2:new=[]
                        else:
                            u=next(iter(A-shared));v=next(iter(B-shared));c=next(iter(shared));new=[f'CX q{u} q{v}',f'CCX q{c} q{v} q{t}',f'CX q{u} q{v}']
                        # Move first CCX right across commuting gates, replace the pair there.
                        moves.append({'index':i,'partner':j,'before':[lines[i],lines[j]],'after':new})
                        lines[i:j+1]=lines[i+1:j]+new;found=True;break
                if not commute(a,b):break
        if not found:i+=1
    return lines,moves

def selftest():
    from itertools import product
    for a,b,c,t in product(range(2),repeat=4):
        orig=t^(a&c)^(b&c);bb=b^a;new=t^(bb&c);assert orig==new and (bb^a)==b
    for lines,expected in [(['CCX q0 q2 q3','CCX q1 q2 q3'],1),(['CCX q0 q2 q3','CCX q2 q0 q3'],1),(['CCX q0 q2 q3','CX q3 q4','CCX q1 q2 q3'],0),(['CCX q0 q2 q3','HMR q4 b0','CCX q1 q2 q3'],0),(['CCX q0 q2 q3','X q5','CCX q1 q2 q3'],1),(['CCX q0 q2 q3 if b1','CCX q1 q2 q3 if b1'],0)]:
        _,moves=optimize(lines);assert len(moves)==expected,(lines,moves)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',nargs='?');p.add_argument('output',nargs='?');a=p.parse_args();selftest()
    if a.input:
        if not a.output:p.error('output required')
        src=Path(a.input).read_text().splitlines();dst,moves=optimize(src);Path(a.output).write_text('\n'.join(dst)+'\n');print(json.dumps({'rewrites':moves,'before':len(src),'after':len(dst)},indent=2))
    else:print('PASS local Boolean identities and barrier regression tests')
