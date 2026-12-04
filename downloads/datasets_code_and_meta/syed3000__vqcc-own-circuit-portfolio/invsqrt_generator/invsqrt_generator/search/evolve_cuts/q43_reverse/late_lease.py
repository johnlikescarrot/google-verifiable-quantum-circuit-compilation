"""Seek an affine catch-up after allowing an unrecovered parked wire to pass through later arithmetic."""
from accum import *
from cubic import compact
from functools import reduce
import operator,numpy as np
N=65536;start=20471;end=38000;rts=(20034,20061,20121,20171);marks={};trace={};seed=935682
Dsites={20034,20061,20121,20171,start}
def grab(i,o,q,b,rec,m,one):
 if i in Dsites:marks[i]=(q.copy(),m,b.copy())
 if start<=i<=end:
    trace[i]=(o,m,b[o.cond] if o.cond is not None and o.cond in b else 0)
scan.run(N,seed,grab)

def drive(q,o,m):
 t=o.name;s=o.qs
 if t=='X':q[s[0]]^=m
 elif t=='CX':q[s[1]]^=q[s[0]]&m
 elif t=='CCX':q[s[2]]^=q[s[0]]&q[s[1]]&m
 elif t=='HMR':q[s[0]]&=~m
 elif t in ('SWAP','CSWAP'):
    a,b=s[-2:];bth=(q[a]^q[b])&m
    if t=='CSWAP':bth&=q[s[0]]
    q[a]^=bth;q[b]^=bth
 else:return False
 return True

def classify(q,orig,m):
 B=Basis();B.add(m,-1)
 for j,p in enumerate(q):B.add(p&m,j)
 ds=[(j,(u^v)&m) for j,(u,v) in enumerate(zip(q,orig)) if (u^v)&m]
 sol={}
 for j,d in ds:
    s=B.sol(d)
    if s is None:return None
    sol[j]=s
 return sol

def worker(rt,ks,stop):
 M=marks[rt][1];ix=np.flatnonzero(np.unpackbits(np.frombuffer(M.to_bytes(N//8,'little'),np.uint8),bitorder='little'))
 if len(ix)>4096:ix=ix[np.linspace(0,len(ix)-1,4096).astype(int)]
 n=len(ix);one=(1<<n)-1;cache={}
 def slim(a):
    if a not in cache:cache[a]=compact(a,ix,N)
    return cache[a]
 p=[slim(x) for x in marks[start][0]];variants={k:p.copy() for k in ks};
 for k,q in variants.items():q[k]=0
 # These classical records are fresh HMR results, permitting a conditional restoration after their respective boundaries.
 regions={one:None};known={}
 for i,(o,m,e) in trace.items():
    if i>stop:break
    mask=slim(m)
    if o.cond in (190,193,195) and i>20523:
       k=o.cond;f=slim(e)
       if k not in known and min(f.bit_count(),(one^f).bit_count())>=200:
          known[k]=i;regions[f]=(k,1);regions[one^f]=(k,0)
    if o.name in ('CCX','HMR','CSWAP') and mask and not (i%4) or i in (20610,20668,21368,25010,30000,35850,37900):
       for k in list(variants):
          q=variants[k]
          for cond,lab in regions.items():
             sol=classify(q,p,cond)
             if sol is not None:
                print('AFFINE HIT',rt,k,i,lab,sol,flush=True)
                yield dict(rt=rt,park=k,at=i,cond=lab,sol=sol)
                if lab is None:del variants[k]
                break
    drive(p,o,mask)
    for q in variants.values():drive(q,o,mask)
    if not variants:break
if __name__=='__main__':
 out=[]
 for r in rts:
    for h in worker(r,(11,12,13,14,28,31,33,35),int(sys.argv[1])):out.append(h)
    print('done branch',r,flush=True)
 (H/'late_lease.json').write_text(json.dumps(out,indent=1))
