"""Emit certified guarded or affine product reuse and zero-wire transfers.

For event flags c,d, actual product is cache+c*b+d*a+c*d. Native cleanup
repays that same Boolean phase, including the conditional global sign.
"""
import argparse,json,shutil,struct,time
from pathlib import Path
import sys
import numpy as np
from numba import njit
sys.path.insert(0,'/workspaces/vqcc/bundle/dqi_frontier/lean_v3_source/parent/tools')
from dqi_chain_named_zero_scan import sections,sha
from dqi_chain_ancestor_zero_scan import allowed_scopes

@njit
def audit_guard_versions(ops,cb,conds,events,nb):
    versions=np.empty(nb,np.int64)
    for j in range(nb):versions[j]=j+1
    next_version=nb+1;ib=ic=ie=0
    for i in range(ops.size):
        code=int(ops[i])
        while ie<events.shape[0] and events[ie,0]==i:
            guard=int(events[ie,12]);version=int(events[ie,13])
            if guard>=0:
                assert code==177 and version==versions[guard]
                assert (code&128)!=0 and int(conds[ic])==guard
            else:
                assert code==49 and version==0
            ie+=1
        if code&128:ic+=1
        cat=(code&127)>>4
        if cat in (4,5):
            bit=int(cb[ib]);ib+=1
            versions[bit]=next_version;next_version+=1
    assert ie==events.shape[0] and ic==conds.size and ib==cb.size

def audit_and_index(path, plan, folder):
    hd,h,sec,regs,arr=sections(path)
    assert sha(path)==plan['input_sha256']
    e=np.load(folder/'events.npy',allow_pickle=False)
    g=np.load(folder/'zero_idle_intervals.npy',allow_pickle=False)
    tree=np.load(folder/'scope_tree.npy',allow_pickle=False)
    regions=np.load(folder/'scope_regions.npy',allow_pickle=False)
    assert np.all(np.diff(e[:,0])>0)
    audit_guard_versions(arr[1],arr[8],arr[9],e,h[2])
    chains=plan['chains']; assert chains
    index=np.full(h[5],-1,np.int64); eventrow=index.copy(); atcache=index.copy()
    begins=np.zeros(h[5],np.bool_); ends=begins.copy(); moves=[]; occupancy={}
    for ci,chain in enumerate(chains):
        ids=chain['event_indices']; rows=e[ids]
        assert len(rows)>=2 and np.all(np.diff(rows[:,0])>0)
        assert all(np.array_equal(row[1:4],rows[0,1:4]) for row in rows)
        assert rows[0,0]==chain['first'] and rows[-1,0]==chain['last']
        scope=int(rows[0,1]); permitted=allowed_scopes(tree[:,0],scope)
        assert np.all(rows[:,12]==rows[0,12]),('guard identity changed inside chain',ci)
        assert np.all(rows[:,13]==rows[0,13]),('guard version changed inside chain',ci)
        slots=chain['route']; assert slots[0][1]==chain['first'] and slots[-1][2]==chain['last']
        assert len(chain['moves'])==len(slots)-1
        for k,(q,start,end) in enumerate(slots):
            assert 0<=q<h[1] and start<=end
            witnesses=g[(g[:,0]==q)&(g[:,1]<=start)&(g[:,2]>=end)]
            if k==len(slots)-1: witnesses=witnesses[witnesses[:,2]>end]
            assert any(int(w[3]) in permitted for w in witnesses),('zero/idle certificate',ci,k)
            assert all(end<l or start>r for l,r in occupancy.get(q,[])),('cache conflict',ci,q)
            occupancy.setdefault(q,[]).append((start,end))
            if k:
                old=slots[k-1]; assert old[2]==start and chain['moves'][k-1]==[start,old[0],q]
                region=regions[(regions[:,0]<=start)&(regions[:,1]>start)]
                assert len(region)==1 and region[0,2]==scope and region[0,3]==0,('disabled/wrong scope transfer',ci,k)
                moves.append([start,old[0],q])
        for source_index, row in zip(ids, rows):
            op,kind,a,b,t,j=map(int,row[[0,4,5,6,7,8]])
            guard=int(row[12]);opcode=int(arr[1][op])
            assert kind==1 and opcode==(177 if guard>=0 else 49) and index[j]<0
            raw=tuple(int(arr[i][j]) for i in (2,3,4))
            assert sorted(raw)==sorted((a,b,t)) if kind==0 else raw==(a,b,t)
            assert len(set(raw))==3
            candidates=[q for q,start,end in slots if start<=op<=end]
            # At a handoff both segments include the boundary for conflict
            # protection; the last segment contains the live value afterward.
            cache=candidates[-1]; assert cache not in raw
            index[j]=ci; eventrow[j]=source_index; atcache[j]=cache
            assert row[10]in(0,1) and row[11]in(0,1)
        begins[int(rows[0,8])]=True; ends[int(rows[-1,8])]=True
    moves.sort(key=lambda row:row[0])
    return (hd,h,sec,regs,arr,e,index,eventrow,atcache,begins,ends,np.array(moves,np.int64).reshape(-1,3))

@njit
def rewrite(ops,a3,b3,t3,a2,t2,a1,cb,conds,e,index,eventrow,cache,begins,ends,moves,nb):
    uses=np.sum(index>=0); n=np.sum(begins); nm=len(moves)
    guard_for_event=np.full(len(index),-1,np.int64);guarded_uses=0;guarded_chains=0
    for j in range(len(index)):
        if index[j]<0: continue
        row=e[eventrow[j]];guard_for_event[j]=row[12]
        if row[12]>=0:guarded_uses+=1
        if begins[j] and row[12]>=0:guarded_chains+=1
    on=ops.size+3*n+nm+4*guarded_chains
    out=np.empty(on,np.uint8)
    x3=np.empty(a3.size-uses+n,np.uint32); y3=x3.copy(); z3=x3.copy()
    x2=np.empty(a2.size+uses+n+nm,np.uint32); z2=x2.copy()
    z1=np.empty(a1.size+n,np.uint32)
    bc=np.empty(cb.size+n,np.uint32); cc=np.empty(conds.size-guarded_uses+n+2*guarded_chains,np.uint32)
    i3=i2=i1=ib=ic=o=o3=o2=o1=ob=oc=mi=0
    for i in range(ops.size):
        while mi<nm and moves[mi,0]==i:
            out[o]=34;o+=1;x2[o2]=moves[mi,1];z2[o2]=moves[mi,2];o2+=1;mi+=1
        code=int(ops[i]);cat=(code&127)>>4;kind=code&15;a=b=t=bv=condition=-1;j=i3
        if cat==3:a=int(a3[i3]);b=int(b3[i3]);t=int(t3[i3]);i3+=1
        elif cat==2:a=int(a2[i2]);t=int(t2[i2]);i2+=1
        elif cat in (1,5):t=int(a1[i1]);i1+=1
        if cat in (4,5):bv=int(cb[ib]);ib+=1
        if code&128:condition=int(conds[ic]);ic+=1
        chain=index[j] if cat==3 else -1
        if chain<0:
            out[o]=code;o+=1
            if cat==3:x3[o3]=a;y3[o3]=b;z3[o3]=t;o3+=1
            elif cat==2:x2[o2]=a;z2[o2]=t;o2+=1
            elif cat in (1,5):z1[o1]=t;o1+=1
            if cat in (4,5):bc[ob]=bv;ob+=1
            if code&128:cc[oc]=condition;oc+=1
            continue
        row=e[eventrow[j]]; a=int(row[5]);b=int(row[6]);t=int(row[7]);guard=int(row[12]);u=int(cache[j])
        assert (code==177 and condition==guard) if guard>=0 else code==49
        if begins[j]:
            out[o]=177 if guard>=0 else 49;o+=1;x3[o3]=a;y3[o3]=b;z3[o3]=u;o3+=1
            if guard>=0:cc[oc]=guard;oc+=1
        out[o]=32 if kind==0 else 33;o+=1;x2[o2]=u;z2[o2]=t;o2+=1
        if ends[j]:
            out[o]=80;o+=1;z1[o1]=u;o1+=1;bc[ob]=nb;ob+=1
            if guard>=0:
                out[o]=129;o+=1;cc[oc]=nb;oc+=1
                out[o]=129;o+=1;cc[oc]=guard;oc+=1
                out[o]=32;o+=1;x2[o2]=a;z2[o2]=b;o2+=1
                out[o]=1;o+=1;out[o]=1;o+=1
            else:
                out[o]=160;o+=1;x2[o2]=a;z2[o2]=b;o2+=1;cc[oc]=nb;oc+=1
    assert mi==nm
    assert (o,o3,o2,o1,ob,oc)==(out.size,x3.size,x2.size,z1.size,bc.size,cc.size)
    return out,x3,y3,z3,x2,z2,z1,bc,cc

def emit(path,plan,folder,target):
    hd,h,sec,regs,a,e,index,er,cache,begin,end,moves=audit_and_index(path,plan,folder)
    new=rewrite(*[a[i] for i in range(1,10)],e,index,er,cache,begin,end,moves,h[2]); nh=list(h);nh[2]+=1
    for i,j in [(4,0),(5,1),(6,4),(7,6),(8,7),(9,8)]:nh[i]=len(new[j])
    with Path(path).open('rb') as src,Path(target).open('xb') as dst:
        dst.write(hd[:16]+struct.pack('<4I9Q',*nh))
        for off,n in regs:src.seek(off);dst.write(src.read(n))
        for i,data in enumerate(new,1):dst.write(struct.pack('<QQ',i,data.nbytes));dst.write(data.tobytes())
        for i in (10,11):off,n=sec[i];src.seek(off);dst.write(struct.pack('<QQ',i,n));dst.write(src.read(n))
    return dict(Q=nh[1],bits=nh[2],static_T=nh[5],old_static_T=h[5],saved_static_T=h[5]-nh[5],chains=len(plan['chains']),moves=len(moves),num_ops=nh[4],sha256=sha(target))

def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--plan',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    a.out.mkdir(exist_ok=False,parents=True);start=time.monotonic();plan=json.loads(a.plan.read_text());r=emit(a.input,plan,a.plan.parent,a.out/'dqi.kmb')
    import kickmix as km
    c=km.Circuit.from_file(a.out/'dqi.kmb',format='kmb');old=km.Circuit.from_file(a.input,format='kmb')
    assert c.num_qubits==old.num_qubits==r['Q'] and c.register_data==old.register_data
    assert len(c)==r['num_ops'] and int(c.operation_statistics().num_toffoli_like)==r['static_T']
    c.to_file(a.out/'canonical_roundtrip.kmb',format='kmb');assert sha(a.out/'canonical_roundtrip.kmb')==r['sha256']
    r.update(status='CERTIFIED_GUARDED_AFFINE_ROUTED_NATIVE_EMITTED_NOT_VERIFIED',input_sha256=sha(a.input),plan_sha256=sha(a.plan),source_sha256=sha(__file__),seconds=time.monotonic()-start)
    (a.out/'report.json').write_text(json.dumps(r,indent=2)+'\n');shutil.copyfile(__file__,a.out/'emitter_source.py');print(json.dumps(r),flush=True)
if __name__=='__main__':main()
