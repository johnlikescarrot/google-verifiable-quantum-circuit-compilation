from cubic import *
from debt_cubic import toarr
import subprocess
N=196608
sites={20034,20061,20121,20171}
def visit(r,o,q,b,rec,m,one):
 if r not in sites:return
 ix=np.flatnonzero(toarr(m,N));assert len(ix)>16384
 ix=ix[np.linspace(0,len(ix)-1,16384).astype(int)]
 a,b,t=o.qs;c,d=ops[r+1].qs[1:];tar=(q[t]^(q[a]&q[b]))&q[c]&q[d]
 if r in (20061,20121):tar^=q[a]&q[b]&q[29]
 if r==20171:tar^=q[a]&q[b]&(q[15]^q[29]^q[34])
 inp=np.packbits(np.stack([toarr(e,N)[ix] for e in q+[tar]]),axis=1,bitorder='little').tobytes();print(r,subprocess.check_output([str(H/'degree')],input=inp).decode(),flush=True)
scan.run(N,838027,visit)
