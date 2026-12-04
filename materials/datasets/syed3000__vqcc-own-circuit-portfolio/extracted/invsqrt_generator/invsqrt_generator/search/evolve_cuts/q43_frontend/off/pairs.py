"""Find pairs of paid updates with matching effects on the final basis state and phase."""
from test import HERE,OPS,prepare
from collections import defaultdict
import hashlib,itertools,json,random,sys
from itertools import combinations
def sim(xs,small,prog,items,exact=False):
 n=len(xs);tile=sum(1<<(j*n) for j in range(len(items)+1));all1=small*tile
 from numpy import packbits,uint8
 q=[int.from_bytes(packbits((xs>>j&1).astype(uint8),bitorder='little').tobytes(),'little')*tile if j<22 else 0 for j in range(43)]
 pos={}
 for k,terms in enumerate(items,1):
    for i in terms:pos[i]=pos.get(i,0)|(small<<(k*n))
 lo=mid=sign=0;fine=[]
 for i,op,ww,gg,v in prog:
    g=gg*tile
    if i in pos:g&=~pos[i]
    if op=='X':q[ww[0]]^=g
    elif op=='CX':q[ww[1]]^=g&q[ww[0]]
    elif op=='CCX':q[ww[2]]^=g&q[ww[0]]&q[ww[1]]
    elif op in ('SWAP','CSWAP'):
        a,b=ww[-2:];d=(q[a]^q[b])&g
        if op=='CSWAP':d&=q[ww[0]]
        q[a]^=d;q[b]^=d
    elif op=='HMR':sign^=(v*tile)&q[ww[0]];q[ww[0]]&=~g
    else:
        for a in ww:g&=q[a]
        if op!='Z_POW':sign^=g
        elif v is None:fine.append(g)
        else:
          if v&1:carry=lo&g;lo^=g;sign^=mid&carry;mid^=carry
          if v&2:sign^=mid&g;mid^=g
          if v&4:sign^=g
 def sig(planes):
    rows=[a^((a&small)*tile) for a in planes]
    if exact:
        v=0
        for a in rows:v|=a
        return [(v>>(n*k))&small for k in range(1,len(items)+1)]
    block=(n+7)//8
    buf=[a.to_bytes(block*(len(items)+1),'little') for a in rows]
    return [hashlib.blake2b(b''.join(t[k*block:(k+1)*block] for t in buf),digest_size=12).hexdigest() for k in range(1,len(items)+1)]
 return (sig(q),sig(fine+[lo,mid,sign]))
def individual(n,seed):
 xs,small,gates,flags=prepare(n,seed)
 sites=[i for i in flags if any(j==i and g for j,_,_,g,_ in gates)]
 d=defaultdict(list);f=defaultdict(list)
 for i in range(0,len(sites),96):
    ss=sites[i:i+96];a,b=sim(xs,small,gates,[[j] for j in ss])
    for j,x,y in zip(ss,a,b):d[x].append(j);f[x,y].append(j)
 keys=set()
 # States unaffected by either deletion include all of the integer sign cleanup blocks.
 for grp in d.values():
    if len(grp)>1:keys.update(combinations(grp,2))
 for grp in f.values():
    if len(grp)>1:keys.update(combinations(grp,2))
 return sorted(keys),len(d)
def verify(n,seed,pairs):
 xs,small,gates,_=prepare(n,seed,prior={});valid=[]
 for i in range(0,len(pairs),96):
    b=pairs[i:i+96];q,p=sim(xs,small,gates,b,True)
    valid.extend(row for row,x,y in zip(b,q,p) if not (x|y))
 print('checked',n,len(pairs),'retained',len(valid),flush=True)
 return valid
def main():
 p,n=individual(192,922344);print('signatures',n,'match pairs',len(p),flush=True)
 p=verify(192,17881,p)
 p=verify(1536,9372,p) if p else []
 p=verify(12288,6399,p) if p else []
 (HERE/'pair_candidates.json').write_text(json.dumps(p));print('candidate pairs',p)
if __name__=='__main__':main()
