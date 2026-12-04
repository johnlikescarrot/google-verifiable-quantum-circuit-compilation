from pathlib import Path
import sys,itertools,json,random
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from scan import SRC,parse_line
from collections import defaultdict
def simulate(lines=None):
    fs=lines or SRC.read_text().splitlines()
    ins=[]
    for i,s in enumerate(fs,1):
        o=parse_line(s)
        if not o or o.name not in ('CCX','CSWAP','CCZ','HMR','BIT_STORE0','BIT_STORE1','BIT_INVERT','PUSH_CONDITION','POP_CONDITION'): continue
        ins.append((i,o.name, next(iter(o.bs), None),o.cond))
    return ins
def run(ins,n,seed,h,force,cache=None,truth=None):
    full=(1<<n)-1
    rnd=random.Random(seed); b=defaultdict(int); stack=[full]; score={}
    for i,op,k,c in ins:
        m=stack[-1] if c is None else stack[-1]&b[c]
        if op=='PUSH_CONDITION':stack.append(m)
        elif op=='POP_CONDITION':stack.pop()
        elif op=='HMR':
            r=rnd.getrandbits(n)
            if i==h['row']:
                if truth is not None:truth.update({z:v for z,v in b.items() if v and v!=full})
                v=m if h['key'] is None else m&(b[h['key']] if h['val'] else ~b[h['key']])
                r= r&~v if force==0 else r|v
            b[k]^=(b[k]^r)&m
        elif op=='BIT_STORE0':b[k]&=~m
        elif op=='BIT_STORE1':b[k]|=m
        elif op=='BIT_INVERT':b[k]^=m
        else:score[i]=m
    return score
def bits(x,n):
    return np.unpackbits(np.frombuffer(x.to_bytes(n//8,'little'),dtype=np.uint8),bitorder='little').astype(np.int16)
def main():
    hs=json.loads((HERE/'coin_hits.json').read_text()); ins=simulate();n=16384; out=[]
    for index,h in enumerate(hs):
        truth={};s0=run(ins,n,44241,h,0,truth=truth);s1=run(ins,n,44241,h,1)
        d=np.zeros(n,dtype=np.int16)
        for i,v in s0.items():
            if s1[i]!=v:d+=bits(s1[i]&~v,n)-bits(v&~s1[i],n)
        if not d.any():continue
        opts=[(abs(d.mean())/2,0 if d.mean()>0 else 1,None,None)]
        for k,v in truth.items():
            v1=np.dot(d.astype(float),bits(v,n))/n;v0=d.mean()-v1
            if v0*v1<0:
                opts.append(((abs(v1)+abs(v0))/2,0 if v1>0 else 1,k,1 if v1>0 else 0))
        sc,force,k,v=max(opts,key=lambda x:x[0])
        out.append(dict(**h,gain=sc,force=force,br=k,pol=v,delta=d.mean(),dmax=int(np.max(np.abs(d)))))
    out.sort(key=lambda x:-x['gain'])
    print(out[:30],flush=True)
    (HERE/'gains.json').write_text(json.dumps(out,indent=1))
if __name__=='__main__':main()
