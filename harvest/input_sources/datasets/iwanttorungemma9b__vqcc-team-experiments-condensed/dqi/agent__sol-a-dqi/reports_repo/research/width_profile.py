"""Own exact live-product and two-wire affine-span rewrites.

Based on our CSWAP-aware exact-expression core; no new quantum cache.
Measured-residue peeling repays HMR phase locally. Direct use excludes every
target that is modified before the source is read again.

Historical parent: v4 exact chain caching, credited Busya PRIME V16.

Adapted from our exact branch scanner; signatures nominate only, full opaque-
product affine vectors certify every identity. Cache wire zero/idle intervals
are certified conservatively including phase gates and disabled gates.
CSWAP uses the exact product control*(left XOR right).

Original scanner documentation: Exact branch-aware AND-retention on closed captured-classical scopes.

64-bit XOR signatures only nominate pairs. Every positive is certified by
comparing the complete affine bit-vectors over opaque exact product atoms.
Epoch resets forget facts. Unknown PUSH branches are tracked assuming the captured predicate true; exact unchanged quantum vectors are preserved at POP, changed ones become fresh independent variables. Cross-epoch branch merges preserve constants only. Copy and reuse must share the identical captured scope. Inline unknown guards remain conservative. A cache wire must
be exactly zero and have no quantum touch over the whole proposed interval.
This is an independent implementation of the public retained-product idea;
no public candidate binary or private scanner is used.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import struct
import sys
import time

import numpy as np
from numba import njit, types
from numba.typed import Dict

ROOT=Path(__file__).resolve().parents[1]
MAGIC=bytes.fromhex('d750c7d5c329d326e3cc9f6834f2b8bf')
DEFAULT=ROOT/'artifacts/continuation-retention-20261031-001/bridge902-native-171-001/dqi.kmb'
EXPECTED='9d3e10d21e2101994a5ac949f8b4d28404196a5eaca014d816f5d0624c4fd54f'
KEYTYPE=types.UniTuple(types.uint64,2)

def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def sections(path):
    """Local format reader; official reader and canonical roundtrip are gates."""
    out={}; regs=[]
    with Path(path).open('rb') as f:
        header=f.read(104);assert header[:16]==MAGIC
        h=struct.unpack_from('<4I9Q',header,16);assert h[0]==2
        while f.tell()<Path(path).stat().st_size:
            off=f.tell();i,n=struct.unpack('<QQ',f.read(16));dataoff=f.tell()
            assert dataoff+n<=Path(path).stat().st_size
            if i==0:regs.append((off,16+n))
            else:
                assert i not in out
                out[i]=(dataoff,n)
            f.seek(n,1)
    assert set(out)==set(range(1,12))
    assert out[1][1]==h[4]
    for i,count in [(2,h[5]),(3,h[5]),(4,h[5]),(5,h[6]),(6,h[6]),(7,h[7]),(8,h[8]),(9,h[9])]:
        assert out[i][1]==4*count,(i,out[i],count)
    arrays={i:np.memmap(path,dtype=np.uint8 if i==1 else '<u4',mode='r',offset=o,shape=(n if i==1 else n//4,)) for i,(o,n) in out.items() if i<=9}
    return header,h,out,regs,arrays

@njit
def same(a,b):
    for j in range(a.size):
        if a[j]!=b[j]:return False
    return True

@njit
def zero(a):
    for j in range(a.size):
        if a[j]:return False
    return True

@njit
def token(i):
    # Not proof data: only a deterministic prefilter. Exact vector comparison
    # handles every collision, including deliberately forced collisions.
    x=np.uint64(i)+np.uint64(0x9e3779b97f4a7c15)
    x=(x^(x>>np.uint64(30)))*np.uint64(0xbf58476d1ce4e5b9)
    x=(x^(x>>np.uint64(27)))*np.uint64(0x94d049bb133111eb)
    return x^(x>>np.uint64(31))

@njit
def fresh(st,hs,q,n):
    st[q,:]=0;st[q,n//64]=np.uint64(1)<<np.uint64(n%64);hs[q]=token(n)
    return n+1


@njit
def live_exact_sum(st,x,y,flip,goal):
    for w in range(goal.size):
        v=np.uint64(0)
        if x>=0:v^=st[x,w]
        if y>=0:v^=st[y,w]
        if flip and w==0:v^=np.uint64(1)
        if v!=goal[w]:return False
    return True

@njit
def live_span2(st,hs,goal,gh,ex0,ex1):
    if zero(goal):return -1,-1,0,True
    one=goal[0]==1
    for w in range(1,goal.size):
        if goal[w]:one=False
    if one:return -1,-1,1,True
    for q in range(st.shape[0]):
        if q==ex0 or q==ex1:continue
        for flip in range(2):
            hh=hs[q]^(token(0)if flip else np.uint64(0))
            if hh==gh and live_exact_sum(st,q,-1,flip,goal):return q,-1,flip,True
    heads=Dict.empty(key_type=types.uint64,value_type=types.int64)
    links=np.full(st.shape[0],-1,np.int64)
    for q in range(st.shape[0]):
        if q==ex0 or q==ex1:continue
        h=hs[q];links[q]=heads[h]if h in heads else np.int64(-1);heads[h]=q
    for q in range(st.shape[0]):
        if q==ex0 or q==ex1:continue
        for flip in range(2):
            hh=gh^hs[q]^(token(0)if flip else np.uint64(0))
            y=heads[hh]if hh in heads else np.int64(-1)
            while y>=0:
                if y!=q and live_exact_sum(st,q,y,flip,goal):return q,y,flip,True
                y=links[y]
    return -1,-1,0,False

@njit
def scan_live(ops,a3,b3,t3,a2,t2,a1,cb,conds,nq,nb,words,maxops,maxret,collision_mask,num_inputs):
    limit=words*64
    st=np.zeros((nq,words),np.uint64);hs=np.zeros(nq,np.uint64)
    nxt=1
    origins=np.zeros(nq,np.int64);origin_snapshots=np.empty((32,nq),np.int64)
    pending=np.full(3,-1,np.int64);pending_scope=0
    zstate=np.zeros(nq,np.uint8)
    zstate[num_inputs:]=1
    live=np.zeros(ops.size,np.uint16)
    need=np.zeros(ops.size,np.uint16)
    events=np.empty((2000000,3),np.int64);nev=0
    nw=0;ns=num_inputs
    # Input syndrome only, not all qubits, is arbitrary.
    for q in range(min(nq,num_inputs)):
        nxt=fresh(st,hs,q,nxt);origins[q]=-1
    known=np.full(nb,-1,np.int8)
    stack=np.empty(32,np.int8);depth=0;unknown=0;false=0
    snapshots=np.empty((32,nq,words),np.uint64)
    known_snapshots=np.empty((32,nb),np.int8)
    snapshot_epochs=np.empty(32,np.int64)
    previous_scopes=np.empty(32,np.int64)
    scope=0;scope_serial=0;closed_restores=0;merged_fresh=0;maxdepth=0
    touch=np.full(nq,-1,np.int64)
    left=np.zeros((limit,words),np.uint64);right=np.zeros((limit,words),np.uint64)
    link=np.full(limit,-1,np.int64)
    start=np.full(limit,-1,np.int64);src=np.full(limit,-1,np.int64)
    source_scope=np.full(limit,-1,np.int64)
    table=Dict.empty(key_type=KEYTYPE,value_type=types.int64)
    out=np.full((a3.size,13),-1,np.int64);nr=0;epochs=0;products=0;exact_matches=0;nominees=0
    gaps=np.full((maxret,4),-1,np.int64);ng=0
    busy=np.full(nq,-1,np.int64)
    i3=i2=i1=ib=ic=0
    for i in range(min(ops.size,maxops)):
        for pq in pending:
            if pq>=0:
                if not zero(st[pq]):origins[pq]=-1
                elif origins[pq]<0:origins[pq]=pending_scope
        for pq in pending:
            if pq>=0:
                zz=1 if zero(st[pq]) else 0
                if zz!=zstate[pq]:
                    zstate[pq]=zz
                    events[nev,:]=np.array([i,pq,zz],np.int64);nev+=1
                    if pq>=num_inputs:nw+=1 if zz==0 else -1
                    else:ns+=1 if zz==0 else -1
        pending[:]=-1
        live[i]=nw
        need[i]=nw
        code=int(ops[i]);cat=(code&127)>>4;kind=code&15
        a=b=t=-1;c=-1;bv=-1
        if cat==3:a=int(a3[i3]);b=int(b3[i3]);t=int(t3[i3]);i3+=1
        elif cat==2:a=int(a2[i2]);t=int(t2[i2]);i2+=1
        elif cat in (1,5):t=int(a1[i1]);i1+=1
        if cat in (4,5):bv=int(cb[ib]);ib+=1
        if code&128:c=int(conds[ic]);ic+=1
        if code==129:
            assert depth<32
            v=known[c];stack[depth]=v
            snapshots[depth,:,:]=st
            origin_snapshots[depth,:]=origins
            known_snapshots[depth,:]=known
            snapshot_epochs[depth]=epochs
            previous_scopes[depth]=scope
            depth+=1;maxdepth=max(maxdepth,depth)
            if v==0:false+=1
            elif v<0:
                unknown+=1;scope_serial+=1;scope=scope_serial
                if false==0:known[c]=1
            continue
        if code==1:
            assert depth>0
            depth-=1;v=stack[depth];scope=previous_scopes[depth]
            if v==0:false-=1
            elif v<0:
                unknown-=1
                if nxt+nq+8>=limit:
                    old=st.copy();nxt=1;hs[:]=0;st[:,:]=0
                    for q in range(nq):
                        is0=zero(old[q]);is1=(old[q,0]==1)
                        for w in range(1,words):
                            if old[q,w]:is1=False
                        if is1:st[q,0]=1;hs[q]=token(0)
                        elif not is0:nxt=fresh(st,hs,q,nxt)
                    table.clear();start[:]=-1;src[:]=-1;source_scope[:]=-1;epochs+=1
                restored=True
                for q in range(nq):
                    equal=(snapshot_epochs[depth]==epochs and same(st[q],snapshots[depth,q]))
                    if not equal:
                        is0=zero(st[q]) and zero(snapshots[depth,q])
                        is1=(st[q,0]==1 and snapshots[depth,q,0]==1)
                        for w in range(1,words):
                            if st[q,w] or snapshots[depth,q,w]:is1=False
                        if not is0 and not is1:
                            nxt=fresh(st,hs,q,nxt);merged_fresh+=1;restored=False
                for q in range(nq):
                    if not zero(st[q]):origins[q]=-1
                    elif zero(snapshots[depth,q]):origins[q]=origin_snapshots[depth,q]
                    else:origins[q]=scope
                if restored:closed_restores+=1
                for j in range(nb):
                    if known[j]!=known_snapshots[depth,j]:known[j]=-1
            for q in range(nq):
                zz=1 if zero(st[q]) else 0
                if zz!=zstate[q]:
                    zstate[q]=zz
                    events[nev,:]=np.array([i+1,q,zz],np.int64);nev+=1
                    if q>=num_inputs:nw+=1 if zz==0 else -1
                    else:ns+=1 if zz==0 else -1
            continue
        # All enclosing unknown PUSH predicates are assumed true locally.
        # End-of-scope exact equality is the only way facts survive globally.
        flag=0 if false else 1
        if c>=0:
            if known[c]==0:flag=0
            elif known[c]<0 and flag!=0:flag=-1
        for q in (a,b,t):
            if q>=num_inputs and zstate[q]:need[i]+=1
        # Touch certificates ignore whether a gate is enabled; this is stronger
        # than needed and protects against dirty phase and classical guards.
        for q in (a,b,t):
            if q>=num_inputs and q>=0 and touch[q]+1<i and zero(st[q]):
                if i-touch[q]>8:
                    assert ng<maxret
                    gaps[ng,:]=np.array([q,touch[q]+1,i,origins[q]],np.int64);ng+=1
            if q>=0:touch[q]=i
        pending[:]=np.array([a,b,t],np.int64);pending_scope=scope
        if nxt+6>=limit:
            # Forget every nonconstant expression, preserving only exact zero
            # and exact one. This weakens the analysis, never proves a match.
            old=st.copy();nxt=1;hs[:]=0;st[:,:]=0
            for q in range(nq):
                is0=zero(old[q]);is1=(old[q,0]==1)
                for w in range(1,words):
                    if old[q,w]:is1=False
                if is1:st[q,0]=1;hs[q]=token(0)
                elif not is0:nxt=fresh(st,hs,q,nxt)
            table.clear();start[:]=-1;src[:]=-1;source_scope[:]=-1;epochs+=1
        if flag==0:continue
        if cat==1:
            if kind==0:continue # Z
            if kind==1:
                if flag==1:st[t,0]^=np.uint64(1);hs[t]^=token(0)
                else:nxt=fresh(st,hs,t,nxt)
            elif kind==2:
                if flag==1:st[t,:]=0;hs[t]=0
                elif not zero(st[t]):nxt=fresh(st,hs,t,nxt)
            else:raise ValueError('unsupported q1 kind')
        elif cat==2:
            if kind==0:continue # CZ
            if kind==1:
                if flag==1:
                    st[t,:]^=st[a,:];hs[t]^=hs[a]
                elif not zero(st[a]):nxt=fresh(st,hs,t,nxt)
            elif kind==2:
                if flag==1:
                    tmp=st[t].copy();st[t,:]=st[a];st[a,:]=tmp
                    sh=hs[t];hs[t]=hs[a];hs[a]=sh
                elif not same(st[t],st[a]):
                    nxt=fresh(st,hs,t,nxt);nxt=fresh(st,hs,a,nxt)
            else:raise ValueError('unsupported q2 kind')
        elif cat==3:
            if flag<0:
                if kind==1:nxt=fresh(st,hs,t,nxt)
                elif kind==2:
                    nxt=fresh(st,hs,b,nxt);nxt=fresh(st,hs,t,nxt)
                continue
            assert kind in (0,1,2)
            best=np.full(13,-1,np.int64);bestcost=1000000
            for variant in range(3 if kind==0 else 1):
                va=a;vb=b;vt=t
                if variant==1:va=a;vb=t;vt=b
                elif variant==2:va=b;vb=t;vt=a
                lhs=st[va].copy();rhs=st[vb].copy()
                lh=hs[va];rh=hs[vb]
                if kind==2:rhs^=st[vt];rh^=hs[vt]
                if zero(lhs) or zero(rhs):continue
                lhs_one=lhs[0]==1;rhs_one=rhs[0]==1
                anti=(lhs[0]^rhs[0])==1
                for ww in range(1,words):
                    if lhs[ww]:lhs_one=False
                    if rhs[ww]:rhs_one=False
                    if lhs[ww]!=rhs[ww]:anti=False
                if anti:continue
                if lhs_one or rhs_one:
                    value=rhs if lhs_one else lhs
                    vh=rh if lhs_one else lh
                    if kind==1:st[t,:]^=value;hs[t]^=vh
                    elif kind==2:
                        st[b,:]^=value;st[t,:]^=value;hs[b]^=vh;hs[t]^=vh
                    continue
                if same(lhs,rhs):
                    if kind==1:st[t,:]^=lhs;hs[t]^=lh
                    elif kind==2:
                        st[b,:]^=lhs;st[t,:]^=lhs;hs[b]^=lh;hs[t]^=lh
                    continue
                aa=lh&collision_mask;bb=rh&collision_mask
                key=(min(aa,bb),max(aa,bb))
                k=table[key] if key in table else np.int64(-1);atom=-1
                while k>=0:
                    nominees+=1
                    if (same(lhs,left[k]) and same(rhs,right[k])) or (same(lhs,right[k]) and same(rhs,left[k])):
                        atom=k;exact_matches+=1;break
                    k=link[k]
                existed=atom>=0
                if atom<0:
                    atom=nxt;nxt+=1;products+=1
                    left[atom,:]=lhs;right[atom,:]=rhs
                    link[atom]=table[key] if key in table else np.int64(-1);table[key]=atom
                if kind==1:
                    st[t,atom//64]^=np.uint64(1)<<np.uint64(atom%64);hs[t]^=token(atom)
                elif kind==2:
                    for q in (b,t):
                        st[q,atom//64]^=np.uint64(1)<<np.uint64(atom%64);hs[q]^=token(atom)
        elif cat==4:
            if flag<0:known[bv]=-1
            elif kind==0:known[bv]=0
            elif kind==1:known[bv]=1
            elif kind==2:
                if known[bv]>=0:known[bv]^=1
            else:raise ValueError('unsupported classical kind')
        elif cat==5:
            assert kind==0
            if flag==1:st[t,:]=0;hs[t]=0
            elif not zero(st[t]):nxt=fresh(st,hs,t,nxt)
            known[bv]=-1
        elif cat==0:
            assert kind in (0,6) # NEG / INFO_TAG
        else:raise ValueError('unsupported category')
    assert depth==0
    for pq in pending:
        if pq>=0:
            if not zero(st[pq]):origins[pq]=-1
            elif origins[pq]<0:origins[pq]=pending_scope
    for q in range(num_inputs,nq):
        if zero(st[q]) and ops.size-touch[q]>8:
            assert ng<maxret
            gaps[ng,:]=np.array([q,touch[q]+1,ops.size,origins[q]],np.int64);ng+=1
    return live,need,events[:nev],np.array([epochs,products,exact_matches,nominees,i3,i2,i1,ib,ic,closed_restores,merged_fresh,maxdepth],np.int64)

def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--words',type=int,default=128);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False);start=time.monotonic()
    hd,h,sec,regs,arr=sections(a.input)
    live,need,events,stats=scan_live(*[arr[i]for i in range(1,10)],h[1],h[2],a.words,2**63-1,3000000,np.uint64(2**64-1),840)
    for name,data in [('live',live),('need',need),('events',events)]:np.save(a.out/(name+'.npy'),data,allow_pickle=False)
    report=dict(status='EXACT_CONSERVATIVE_ZERO_LIVENESS',source_sha256=sha(a.input),Q=h[1],ops=h[4],words=a.words,stats=stats.tolist(),events=len(events),peak_live=int(live.max()),peak_need=int(need.max()),seconds=time.monotonic()-start)
    (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
if __name__=='__main__':main()
