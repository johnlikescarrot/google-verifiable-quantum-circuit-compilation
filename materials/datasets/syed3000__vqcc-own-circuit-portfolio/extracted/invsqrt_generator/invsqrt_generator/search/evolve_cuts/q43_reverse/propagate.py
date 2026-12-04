"""Transport the displacement erased by the native future q34 HMR backwards through the live divider bank."""
from drop import *
N=65536;start=16910;end=17418;st={}
def v(i,o,q,b,rec,m,one):
 if start<=i<=end:st[i]=(q.copy(),m,b.copy() if i in [16990,17040,17106,17149] else None)
scan.run(N,661903,v)
for rt in [16990,17040,17106,17149]:
 m=st[rt][1];D=[0]*43;D[34]=m;sign=0
 for i in range(end-1,rt-1,-1):
    if i not in st:continue
    p,a,_=st[i];o=ops[i];u=o.qs;t=o.name
    if t=='CX':D[u[1]]^=D[u[0]]&a
    elif t=='CCX':
       x,y,z=u;D[z]^=a&((D[x]&p[y])^(D[y]&p[x])^(D[x]&D[y]))
    elif t=='Z':sign^=D[u[0]]&a
    elif t=='CZ':
       x,y=u;sign^=a&((D[x]&p[y])^(D[y]&p[x])^(D[x]&D[y]))
    elif t=='CCZ':
       x,y,z=u;sign^=a&((p[x]&p[y]&p[z])^((p[x]^D[x])&(p[y]^D[y])&(p[z]^D[z])))
    elif t=='Z_POW' and D[u[0]]&a:print('fractional affected',i)
 p,a,cl=st[rt];print('at',rt,'deltas',[(j,'1' if x==m else f'{(x&m).bit_count()/m.bit_count():.2f}') for j,x in enumerate(D) if x&m], 'final sign',round((sign&m).bit_count()/m.bit_count(),3),flush=True)

 L=Basis();L.add(m,(-1,));
 for j,bs in enumerate(p):L.add(bs&m,(j,))
 for k in (7,8,16):
    if D[k]&m not in (0,m): print('  d',k,L.sol(D[k]&m),'r*d',L.sol(D[k]&p[34]&m))
 qB=Basis();qB.add(m,(-1,));
 for j in range(43):
    qB.add(p[j]&m,(j,))
    for h in range(j):qB.add(p[j]&p[h]&m,(j,h))
 qr=qB.sol(sign&p[34]&m);print('  phase quadratic local', None if qr is None else len(qr))
