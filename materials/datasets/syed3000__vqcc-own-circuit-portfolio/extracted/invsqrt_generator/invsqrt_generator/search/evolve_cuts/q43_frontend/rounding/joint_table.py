"""Find every affordable GF(2) dependency across all jointly legal table words."""
from pathlib import Path
import json
P=Path(__file__).resolve().parent
J=json.loads((P/'table_compression.json').read_text())['choices']
def nul(rows,n=27):
    piv={}
    for m in rows:
        while m:
            k=m.bit_length()-1
            if k not in piv:piv[k]=m;break
            m^=piv[k]
    b=[]
    for k in range(n):
        if k in piv:continue
        val=1<<k
        for j,row in sorted(piv.items()):
            if (val&row).bit_count()&1:val|=1<<j
        b.append(val)
    return b
def vec(i,a,s):return 1|(i<<1)|(a<<7)|(s<<20)
def try_margin(m):
    rows=[[(vec(i,a,s),a,s,mm) for a,s,mm in rr if mm>=m]for i,rr in enumerate(J)]
    if min(map(len,rows))==0:return []
    basis=nul([rr[0][0]for rr in rows if len(rr)==1])
    allvals=[0]
    for n in basis:allvals += [p^n for p in allvals]
    forms=[]
    for f in allvals[1:]:
        if not (f>>7):continue
        choices=[[r for r in rr if not ((r[0]&f).bit_count()&1)] for rr in rows]
        if any(not r for r in choices):continue
        best=[max(rr,key=lambda z:z[-1])for rr in choices]
        forms.append(dict(mask=f,real_margin=min(r[3]for r in best),A=[r[1]for r in best],S=[r[2]for r in best]))
    print('margin',m,'freechart dim',len(basis),'surviving affine relations',len(forms),flush=True)
    return forms
if __name__=='__main__':
    res={str(m):try_margin(m)for m in [1,1000000,10000000,18000000,25000000,28660648]}
    (P/'joint_compression.json').write_text(json.dumps(res,indent=1))
