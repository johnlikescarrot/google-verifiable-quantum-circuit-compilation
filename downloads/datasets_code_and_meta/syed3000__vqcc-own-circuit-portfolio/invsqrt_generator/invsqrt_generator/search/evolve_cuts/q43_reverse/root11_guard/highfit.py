from tailfit import *
FIELDS={'N':pk(negative),'t':pk(t),'g':pk(gt)}
FIELDS.update({f'C{i}':pk((c>>i)&1) for i in range(9,14)})
B=Basis();B.add(one,());Hh=[pk((ss>>(i+1))&1) for i in range(4)]
for deg in range(1,6):
 for cc in itertools.combinations(FIELDS,deg):
    v0=one
    for k in cc:v0&=FIELDS[k]
    B.add(v0,cc)
 ssx=[B.sol(x) for x in Hh]
 print(deg,'rank',len(B.src),[None if s0 is None else len(s0) for s0 in ssx])
 if all(s is not None for s in ssx):
    print(ssx)
    break
