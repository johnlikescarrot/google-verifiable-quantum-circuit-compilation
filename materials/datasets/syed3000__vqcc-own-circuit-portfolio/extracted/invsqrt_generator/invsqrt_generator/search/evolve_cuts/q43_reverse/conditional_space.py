from cubic import *
def v(i,o,q,b,rec,act,one):
 if i not in (17000,20034,20061,20121,20171):return
 masks={};curr=None
 for k in sorted(rec,key=rec.get,reverse=True)[:350]:
    v=b.get(k,0)&act
    if min(v.bit_count(),(act^v).bit_count())<280:continue
    masks.setdefault(v,(k,1));masks.setdefault(v^act,(k,0))
 hits=[]
 for m,(k,z) in masks.items():
    # data on branches, use first 2048 enumerated shots
    N=65536;ix=np.flatnonzero(np.unpackbits(np.frombuffer(m.to_bytes(N//8,'little'),np.uint8),bitorder='little'))[:256]
    sm=[compact(s,ix,N) for s in q]
    B=Basis();B.add((1<<len(ix))-1,-1)
    for j,s in enumerate(sm):
        sol=B.sol(s)
        if sol is not None:
            t=0
            for p in sol:t^=one if p==-1 else q[p]
            if (t^q[j])&m==0:hits.append([k,z,j,sol])
        B.add(s,j)
 print('conditional space',i,len(masks),hits[:30],flush=True)
 (H/f'branchspace{i}.json').write_text(json.dumps(hits))
scan.run(65536,77191,v)
