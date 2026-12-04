from bank_kernel import *
from itertools import combinations
import random
def run():
    t,F=collect_all({28376,28633,28636,28693,28718,28732});q=t[28376][0];end=t[28732][0]
    ports=[7,9,10,15,20,28,30,31,32,33];orig={j:q[j]for j in ports};targets={j:end[j] for j in (7,19,13,34)}
    for suffix in [(),(7,),(19,),(13,),(34,),(7,19),(7,13),(7,19,13)]:
        k={**orig,**{j+43:targets[j]for j in suffix}}
        B=basis(k,F)
        print('with',suffix,'target',[(j,None if (s:=B.sol(z))is None else len(decompose(s)['pairs']))for j,z in targets.items()if j not in suffix])
    for count in (1,2,3):
        # Probe all retained quadratic helpers for a short output schedule.
        t2,F=collect_all(set(GATES));arr={}
        for row in GATES[:7]:
            v=t2[row][0];a,b,_=scan.parse_line(P[row-1]).qs;arr[row]=v[a]&v[b]
        for sub in combinations(arr,count):
            B=basis({**orig,**{j:arr[j]for j in sub}},F)
            hits={i:len(decompose(r)['pairs']) for i,z in targets.items()if (r:=B.sol(z))is not None}
            if hits and min(hits.values())+count<=4:print('retain',sub,hits)
if __name__=='__main__':run()
