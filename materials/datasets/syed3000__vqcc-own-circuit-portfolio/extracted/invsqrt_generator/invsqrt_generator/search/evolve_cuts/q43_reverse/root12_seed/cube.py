"""Reorder the three factors of the deferred root-recovery cubic to absorb quadratic terms."""
from bank_kernel import *
from collections import Counter
def trace():
    q=[1<<j for j in range(43)];bit=1<<43;paid={};pvec=[v for v in q]
    for r in range(28562,28619):
        o=scan.parse_line(P[r-1]);j=o.qs
        if o.name=='CX':q[j[1]]^=q[j[0]]
        if o.name=='X':q[j[0]]^=bit
        if o.name=='CCX':
            paid[r]=[q[j[0]],q[j[1]]];new=1<<(44+len(paid)-1);q[j[2]]^=new
    def named(z):return [j for j in range(49)if z>>j&1]
    for j,v in paid.items():print(j,[named(x)for x in v])
    fac=sum([paid[j]for j in(28572,28587)],[]);cube=[*paid[28610],paid[28618][0]]
    for a in range(1,16):
        e=reduce(xor,[fac[j]for j in range(4)if a>>j&1])
        for b in range(1,8):
            c=reduce(xor,[cube[j]for j in range(3)if b>>j&1])
            if e==c:print('intersect',a,b)
    return paid
if __name__=='__main__':trace()
