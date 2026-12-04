"""Follow the Pauli X difference caused by omitting each CCX through affine gates."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scan import SRC, parse_line
from collections import Counter
src=SRC.read_text().splitlines()
ops=[None]+[parse_line(x) for x in src]
st=[];scope={}
for i,op in enumerate(ops):
    if not op:continue
    scope[i]=tuple(st)
    if op.name=='PUSH_CONDITION':st.append(i)
    if op.name=='POP_CONDITION': st.pop()
counts=Counter()
for i,op in enumerate(ops):
    if not op or op.name!='CCX' or 8400<=i<=9500:continue
    a,b,t=op.qs; D={t}; erases=[]; faz=[]
    outer=scope[i]
    for k in range(i+1,min(len(ops),i+2200)):
        z=ops[k];n=z.name;u=z.qs; s=scope[k]
        if s[:len(outer)]!=outer or 8400<=k<=9500: break
        always=s==outer and z.cond is None
        touch=D.intersection(u)
        if not touch:continue
        if n=='X':continue
        if n=='CX':
            if u[0] in D:
                if not always:break
                D.symmetric_difference_update([u[1]])
        elif n=='SWAP':
            if len(touch)==1:
                if not always:break
                D.symmetric_difference_update(u)
        elif n=='CCX':
            if set(u[:2])&D: break
        elif n=='CSWAP':
            if u[0] in D or len(touch)==1:break
        elif n=='HMR':
            if not always:break
            D.remove(u[0]);erases.append((k,z.bs[0]))
        elif n in ('Z','CZ','CCZ'):faz.append((k,n,tuple(sorted(touch)),s[len(outer):],z.cond))
        else:break
        if not D:
            counts['success']+=1
            paid=[(k,n,c,r) for k,n,d,c,r in faz if n!='Z']
            if len(paid)<=4:
                print(i,op.line,k,erases,paid)
            break
print(counts)
