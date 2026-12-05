"""Own v4 exact-expression chain caching with exact zero-fact scope provenance, motivated by credited Busya PRIME V16.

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
def scan(ops,a3,b3,t3,a2,t2,a1,cb,conds,nq,nb,words,maxops,maxret,collision_mask,num_inputs,capacity_words=0):
    if capacity_words<=0:capacity_words=words
    vec_words=min(words,capacity_words)
    limit=vec_words*64
    st=np.zeros((nq,vec_words),np.uint64);hs=np.zeros(nq,np.uint64)
    nxt=1
    origins=np.zeros(nq,np.int64);origin_snapshots=np.empty((32,nq),np.int64)
    pending=np.full(3,-1,np.int64);pending_scope=0
    # Input syndrome only, not all qubits, is arbitrary.
    for q in range(min(nq,num_inputs)):
        nxt=fresh(st,hs,q,nxt);origins[q]=-1
    known=np.full(nb,-1,np.int8)
    stack=np.empty(32,np.int8);depth=0;unknown=0;false=0
    snapshots=np.empty((32,nq,vec_words),np.uint64)
    known_snapshots=np.empty((32,nb),np.int8)
    snapshot_epochs=np.empty(32,np.int64)
    previous_scopes=np.empty(32,np.int64)
    scope=0;scope_serial=0;closed_restores=0;merged_fresh=0;maxdepth=0
    touch=np.full(nq,-1,np.int64)
    left=np.zeros((limit,vec_words),np.uint64);right=np.zeros((limit,vec_words),np.uint64)
    link=np.full(limit,-1,np.int64)
    start=np.full(limit,-1,np.int64);src=np.full(limit,-1,np.int64)
    source_scope=np.full(limit,-1,np.int64)
    table=Dict.empty(key_type=KEYTYPE,value_type=types.int64)
    out=np.full((3*a3.size,10),-1,np.int64);nr=0;epochs=0;products=0;exact_matches=0;nominees=0
    gaps=np.full((maxret,4),-1,np.int64);ng=0
    busy=np.full(nq,-1,np.int64)
    i3=i2=i1=ib=ic=0
    rewrites=np.full((a3.size,11),-1,np.int64);nrw=0
    wiretable=Dict.empty(key_type=types.uint64,value_type=types.int64)
    pairtable=Dict.empty(key_type=types.uint64,value_type=types.int64)
    for i in range(min(ops.size,maxops)):
        for pq in pending:
            if pq>=0:
                if not zero(st[pq]):origins[pq]=-1
                elif origins[pq]<0:origins[pq]=pending_scope
        pending[:]=-1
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
                        for w in range(1,vec_words):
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
                        for w in range(1,vec_words):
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
            continue
        # All enclosing unknown PUSH predicates are assumed true locally.
        # End-of-scope exact equality is the only way facts survive globally.
        flag=0 if false else 1
        if c>=0:
            if known[c]==0:flag=0
            elif known[c]<0 and flag!=0:flag=-1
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
                for w in range(1,vec_words):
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
            action=-1;source=-1
            # All predicates are proved using full opaque-product affine vectors.
            # action: 0 drop, 1 CX(source,t), 2 CZ(a,b), 3 SWAP(b,t),
            # 4 CX(a,b);CX(a,t), 5 HMR reconstruct residual source/0/1.
            ca=constant(st[a]);cbv=constant(st[b]);ct=constant(st[t])
            ab=relation(st[a],st[b]);at=relation(st[a],st[t]);bt=relation(st[b],st[t])
            if kind==1:
                if ca==0 or cbv==0 or ab==1:action=0
                elif ca==1:action=1;source=b
                elif cbv==1 or ab==0:action=1;source=a
            elif kind==0:
                if ca==0 or cbv==0 or ct==0:action=0
                elif ca==1:action=2;va=b;vb=t
                elif cbv==1:action=2;va=a;vb=t
                elif ct==1 or at==0 or bt==0:action=2;va=a;vb=b
                elif ab==0:action=2;va=a;vb=t
                elif ab==1 or at==1 or bt==1:action=0
                else:
                    total=st[a]^st[b]^st[t];v=constant(total)
                    if v==0:action=0
                    elif v==1:action=2;va=a;vb=b
            else:
                if ca==0 or bt==0:action=0
                elif ca==1:action=3
                elif bt==1:action=4
                else:
                    v=relation(st[a],st[b]^st[t])
                    if v==0:action=4
                    elif v==1:action=0
            if action>=0 and code in (48,49,50):
                ra=va if action==2 else a;rb=vb if action==2 else b
                rewrites[nrw,:]=np.array([i,action,ra,rb,t,source,scope,-1,-1,-1,0],np.int64);nrw+=1
            for variant in range(3 if kind==0 else 1):
                va=a;vb=b;vt=t
                if variant==1:va=a;vb=t;vt=b
                elif variant==2:va=b;vb=t;vt=a
                lhs=st[va].copy();rhs=st[vb].copy()
                lh=hs[va];rh=hs[vb]
                if kind==2:rhs^=st[vt];rh^=hs[vt]
                # Canonicalize the 2D Boolean factor span. uv=(u+v)v+v;
                # stripping affine constants and RREF are exact for arbitrary
                # Boolean-valued opaque atoms, not only independent symbols.
                correction=np.zeros(vec_words,np.uint64);ch=np.uint64(0)
                if lhs[0]&np.uint64(1):
                    lhs[0]^=np.uint64(1);lh^=token(0)
                    correction^=rhs;ch^=rh
                if rhs[0]&np.uint64(1):
                    rhs[0]^=np.uint64(1);rh^=token(0)
                    correction^=lhs;ch^=lh
                if not zero(lhs) and not zero(rhs) and not same(lhs,rhs):
                    lp=highest(lhs);rp=highest(rhs)
                    if lp==rp:
                        lhs^=rhs;lh^=rh;correction^=rhs;ch^=rh
                        lp=highest(lhs)
                    if lp<rp:
                        tmp=lhs;lhs=rhs;rhs=tmp
                        sh=lh;lh=rh;rh=sh
                        pp=lp;lp=rp;rp=pp
                    if (lhs[rp//64]>>np.uint64(rp%64))&np.uint64(1):
                        lhs^=rhs;lh^=rh;correction^=rhs;ch^=rh
                if kind==1:st[t,:]^=correction;hs[t]^=ch
                elif kind==2:
                    for q in (b,t):st[q,:]^=correction;hs[q]^=ch
                if zero(lhs) or zero(rhs):continue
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
                if atom<0:
                    atom=nxt;nxt+=1;products+=1
                    left[atom,:]=lhs;right[atom,:]=rhs
                    link[atom]=table[key] if key in table else np.int64(-1);table[key]=atom
                if code in (48,49,50):
                    out[nr,:]=np.array([i,scope,epochs,atom,kind,va,vb,vt,i3-1,variant],np.int64);nr+=1
                if kind==1:
                    st[t,atom//64]^=np.uint64(1)<<np.uint64(atom%64);hs[t]^=token(atom)
                elif kind==2:
                    for q in (b,t):
                        st[q,atom//64]^=np.uint64(1)<<np.uint64(atom%64);hs[q]^=token(atom)
            if action<0 and code==49:
                residual=st[t];residual_hash=hs[t]
                v=constant(residual);source=-3;source2=-1;source3=-1;source4=-1;flip=0
                if v==0:source=-1
                elif v==1:source=-2
                else:
                    for q in range(nq):
                        if q==t:continue
                        if hs[q]==residual_hash or hs[q]==(residual_hash^token(0)):
                            rv=relation(st[q],residual)
                            if rv>=0:source=q;flip=rv;break
                    if source==-3:
                        wiretable.clear()
                        for q in range(nq):
                            if q!=t:wiretable[hs[q]]=q
                        for q in range(nq):
                            if q==t:continue
                            for f in range(2):
                                key=residual_hash^hs[q]
                                if f:key^=token(0)
                                if key in wiretable:
                                    r=wiretable[key]
                                    if r==q:continue
                                    rv=relation(st[q]^st[r],residual)
                                    if rv==f:source=q;source2=r;flip=f;break
                            if source!=-3:break
                if source==-3:
                        # Three-wire parity; full vectors certify candidates after hash nomination.
                        for q in range(nq):
                            if q==t:continue
                            for r in range(q+1,nq):
                                if r==t:continue
                                key=residual_hash^hs[q]^hs[r]
                                for f in range(2):
                                    kkey=key^(token(0) if f else np.uint64(0))
                                    if kkey in wiretable:
                                        z=wiretable[kkey]
                                        if z==q or z==r or z==t:continue
                                        rv=relation(st[q]^st[r]^st[z],residual)
                                        if rv==f:source=q;source2=r;source3=z;flip=f;break
                                if source!=-3:break
                            if source!=-3:break
                if source==-3:
                    # Four-wire parity: pair hashes nominate, exact affine vectors certify.
                    pairtable.clear()
                    for q in range(nq):
                        if q==t:continue
                        for r in range(q+1,nq):
                            if r!=t:pairtable[hs[q]^hs[r]]=q*nq+r
                    for q in range(nq):
                        if q==t:continue
                        for r in range(q+1,nq):
                            if r==t:continue
                            rem=residual_hash^hs[q]^hs[r]
                            for f in range(2):
                                key=rem^(token(0) if f else np.uint64(0))
                                if key in pairtable:
                                    packed=pairtable[key];x=packed//nq;y=packed%nq
                                    if x in (q,r,t) or y in (q,r,t):continue
                                    rv=relation(st[q]^st[r]^st[x]^st[y],residual)
                                    if rv==f:source=q;source2=r;source3=x;source4=y;flip=f;break
                            if source!=-3:break
                        if source!=-3:break
                if source!=-3:
                    rewrites[nrw,:]=np.array([i,5,a,b,t,source,scope,source2,source3,source4,flip],np.int64);nrw+=1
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
    return rewrites[:nrw],np.array([epochs,products,exact_matches,nominees,i3,i2,i1,ib,ic,closed_restores,merged_fresh,maxdepth],np.int64)


@njit
def constant(v):
    if v[0]>1:return -1
    for j in range(1,v.size):
        if v[j]:return -1
    return int(v[0])

@njit
def relation(u,v):
    if (u[0]^v[0])>1:return -1
    for j in range(1,u.size):
        if u[j]!=v[j]:return -1
    return int(u[0]^v[0])

@njit
def highest(v):
    for j in range(v.size-1,-1,-1):
        if v[j]:
            z=v[j];p=0
            while z>>np.uint64(1):z>>=np.uint64(1);p+=1
            return j*64+p
    return -1
