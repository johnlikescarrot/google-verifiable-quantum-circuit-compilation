"""Exact affine-fact simplification and measurement uncompute for Kickmix KMB.

Derived symbolic analysis from Atakan Aldemir's credited DQI v4 scanner.
Full affine vectors over opaque exact product atoms certify every rewrite.
Hash values only prefilter equality, never establish a fact. No verifier is
modified. Rewrites preserve phase on every initialized circuit input and all
measurement outcomes. This is a research candidate, not a correctness claim
for the complete decoder until official verification has passed.
"""
import argparse,json,struct,time,hashlib,shutil
from pathlib import Path
from collections import Counter
import numpy as np
from exact_mbu_scan import scan,sections,sha


def replacements(row,nb):
    i,action,a,b,t,source,scope=map(int,row)
    # Instruction tuple: code, q_operands, classical operand, inline condition.
    def op(code,*qs,bit=None,cond=None):return code,qs,bit,cond
    if action==0:return []
    if action==1:return [op(33,source,t)]
    if action==2:return [op(32,a,b)]
    if action==3:return [op(34,b,t)]
    if action==4:return [op(33,a,b),op(33,a,t)]
    assert action==5
    ops=[op(80,t,bit=nb),op(160,a,b,cond=nb)]
    if source>=0:ops += [op(144,source,cond=nb),op(33,source,t)]
    elif source==-2:ops += [op(128,cond=nb),op(17,t)]
    else:assert source==-1
    return ops


class SectionWriter:
    def __init__(self,path,dtype):
        self.file=path.open('wb');self.dtype=dtype;self.items=[];self.count=0
    def add(self,*values):
        self.items.extend(values);self.count+=len(values)
        if len(self.items)>=65536:self.flush()
    def flush(self):
        if self.items:self.file.write(np.asarray(self.items,dtype=self.dtype).tobytes());self.items=[]
    def close(self):self.flush();self.file.close()


def emit(path,rows,out):
    """Stream mmap-backed source arrays; never load an entire Circuit."""
    header,h,sec,regs,arr=sections(path);out=Path(out);out.mkdir(exist_ok=False,parents=True)
    writers={i:SectionWriter(out/f'section{i}.tmp',np.uint8 if i==1 else '<u4') for i in range(1,10)}
    lookup={int(r[0]):r for r in rows};j3=j2=j1=jb=jc=0
    def write(code,qs,bit,condition):
        cat=(code&127)>>4;writers[1].add(code)
        if cat==3:
            for si,q in zip((2,3,4),qs):writers[si].add(q)
        elif cat==2:
            for si,q in zip((5,6),qs):writers[si].add(q)
        elif cat in (1,5):writers[7].add(*qs)
        if cat in (4,5):writers[8].add(bit)
        if code&128:writers[9].add(condition)
    for i,code0 in enumerate(arr[1]):
        code=int(code0);cat=(code&127)>>4;qs=();bit=None;condition=None
        if cat==3:qs=tuple(int(arr[s][j3]) for s in (2,3,4));j3+=1
        elif cat==2:qs=tuple(int(arr[s][j2]) for s in (5,6));j2+=1
        elif cat in (1,5):qs=(int(arr[7][j1]),);j1+=1
        if cat in (4,5):bit=int(arr[8][jb]);jb+=1
        if code&128:condition=int(arr[9][jc]);jc+=1
        if i in lookup:
            assert code in (48,49,50)
            for op in replacements(lookup[i],h[2]):write(*op)
        else:write(code,qs,bit,condition)
    for w in writers.values():w.close()
    nh=list(h);nh[2]+=int(any(int(r[1])==5 for r in rows))
    for field,section in ((4,1),(5,2),(6,5),(7,7),(8,8),(9,9)):nh[field]=writers[section].count
    target=out/'dqi.kmb'
    with path.open('rb') as src,target.open('xb') as dst:
        dst.write(header[:16]+struct.pack('<4I9Q',*nh))
        for offset,n in regs:src.seek(offset);shutil.copyfileobj(LimitedReader(src,n),dst,1<<20)
        for i in range(1,12):
            if i<=9:
                p=out/f'section{i}.tmp';dst.write(struct.pack('<QQ',i,p.stat().st_size))
                with p.open('rb') as f:shutil.copyfileobj(f,dst,1<<20)
                p.unlink()
            else:
                offset,n=sec[i];dst.write(struct.pack('<QQ',i,n));src.seek(offset)
                shutil.copyfileobj(LimitedReader(src,n),dst,1<<20)
    return dict(Q=nh[1],static_T=nh[5],old_static_T=h[5],saved_static_T=h[5]-nh[5],ops=nh[4],sha256=sha(target))


class LimitedReader:
    def __init__(self,f,n):self.f=f;self.n=n
    def read(self,n=-1):
        n=self.n if n<0 else min(n,self.n);d=self.f.read(n);self.n-=len(d);return d


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',required=True,type=Path);p.add_argument('--out',required=True,type=Path)
    p.add_argument('--num-inputs',default=840,type=int);p.add_argument('--words',default=256,type=int);p.add_argument('--collision-bits',default=64,type=int)
    p.add_argument('--emit',action='store_true');a=p.parse_args();start=time.monotonic()
    hd,h,sec,regs,arr=sections(a.input)
    rows,stats=scan(*[arr[i] for i in range(1,10)],h[1],h[2],a.words,2**63-1,3000000,np.uint64(2**a.collision_bits-1),a.num_inputs)
    if a.emit:report=emit(a.input,rows,a.out)
    else:a.out.mkdir(exist_ok=False,parents=True);report={}
    np.save(a.out/'rewrites.npy',rows,allow_pickle=False)
    report.update(status='EXACT_SYMBOLIC_REWRITES_NOT_OFFICIALLY_VERIFIED',input_sha256=sha(a.input),rewrites=len(rows),actions=dict(Counter(map(int,rows[:,1]))),stats=stats.tolist(),words=a.words,seconds=time.monotonic()-start,scanner_sha256=sha(Path(__file__).with_name('exact_mbu_scan.py')),emitter_sha256=sha(__file__),num_inputs=a.num_inputs,collision_bits=a.collision_bits)
    (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
if __name__=='__main__':main()
