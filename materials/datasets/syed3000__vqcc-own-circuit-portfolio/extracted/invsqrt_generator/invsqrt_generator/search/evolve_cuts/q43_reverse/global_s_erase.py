"""Allow coherent S phases at different times to generate additional signs that erase expensive carry measurements."""
from global_erase import *
Q=[j for j in todo if sites[j]>=1.0]
class Lift2:
 def __init__(self):self.d={}
 def add(self,x,h=0):
    while x and x.bit_length() in self.d:
       y,e=self.d[x.bit_length()];h^=e^(x&y);x^=y
    if x:self.d[x.bit_length()]=(x,h);return 0
    return h
S={};queue=[]
def see2(row,o,q,b,rec,act,all1):
 if row in Q:queue.append(row)
 if queue and not scope[row] and o.cond is None:
    for i in queue[:]:
        if i<row:S[i]=(row,tuple(q));queue.remove(i)
scan.run(N,451279,see2);hits=[]
for i in sorted(Q,key=lambda i:-sites[i]):
 m=masks[i];f=tar[i]&m;Z=Basis();L=Lift2();Z.add(m,0);L.add(m);nr=0
 for x,co in items:
    if co[0]<=i:break
    x&=m;Z.add(x,1);h=L.add(x)
    if h:Z.add(h,2)
 off=len(Z.src);r,q=S[i]
 for a,x in enumerate(q):
    for b in range(a):Z.add(q[b]&x&m,3)
 s=Z.sol(f)
 if s is not None:
    hits.append(dict(i=i,g=sites[i],gates=len(s)));print('GLOBAL S HIT',i,sites[i],len(s),flush=True)
 print('tested S',i,off,len(Z.src),flush=True)
(H/'global_s_erase.json').write_text(json.dumps(hits))
