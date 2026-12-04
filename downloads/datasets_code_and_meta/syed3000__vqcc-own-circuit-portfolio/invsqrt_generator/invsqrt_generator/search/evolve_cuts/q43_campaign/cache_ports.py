"""Price a temporal affine encoding of a later quantum AND, including its exact HMR erasure."""
import bisect
import json
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'q43_pair'))
from shared import run, scan, parse_line


def reduce_vec(v, table):
    expression=0
    while v and (hit:=table.get(v.bit_length())) is not None:
        v^=hit[0];expression^=hit[1]
    return v,expression


def insert(table,value,tag):
    value,extra=reduce_vec(value,table)
    if value:table[value.bit_length()]=value,tag^extra


def chart(n,seed):
    gates={};seen={};raw=scan.SRC.read_text().splitlines();ops={};level=0;unconditional=set();uses=[[] for _ in range(43)]
    for i,line in enumerate(raw,1):
        o=parse_line(line)
        if o is None:continue
        ops[i]=o
        for j in o.qs:uses[j].append(i)
        if not level and o.cond is None:unconditional.add(i)
        if o.name=='PUSH_CONDITION':level+=1
        if o.name=='POP_CONDITION':level-=1
    for w in uses:w.append(len(raw)+1)
    def visit(i,o,qs,b,rec,cm,full):
        if i not in unconditional or o.name not in ('HMR','CCX','CCZ','CSWAP'):return
        q=tuple(seen.setdefault(v,v) for v in qs);gates[i]=(o.name,o.qs,q)
    run(n,seed,visit)
    return gates,uses


def options(i,now,full):
    name,p,q=now
    if name=='CCX':yield (p[0],p[1]),q[p[0]]&q[p[1]],(p[2],)
    if name=='CSWAP':yield (p[0],p[1],p[2]),q[p[0]]&(q[p[1]]^q[p[2]]),(p[1],p[2])
    if name=='CCZ':
        for j in range(3):yield (p[j],p[(j+1)%3]),q[p[j]]&q[p[(j+1)%3]],()


def collect(n,seed,window):
    gates,uses=chart(n,seed);rows=sorted(gates);full=(1<<n)-1;findings=[]
    for j,i in enumerate(rows):
        now=gates[i]
        if now[0]=='HMR':continue
        for ctr,target,exclude in options(i,now,full):
            base={};insert(base,full,1<<86)
            for b,val in enumerate(now[2]):
                if b not in exclude:insert(base,val,1<<(43+b))
            residual,base_xor=reduce_vec(target,base)
            if not residual:continue
            projections={};last_signature=None;num=0
            for s in reversed(rows[max(0,j-window):j]):
                pre=gates[s][2];cols=[]
                for w,val in enumerate(pre):
                    if val not in projections:projections[val]=reduce_vec(val,base)
                    v,tag=projections[val]
                    if v:cols.append((v,tag^(1<<w)))
                signature=tuple(v for v,t in cols)
                if signature==last_signature:continue
                last_signature=signature
                basis={}
                for v,tag in cols:insert(basis,v,tag)
                rem,sol=reduce_vec(residual,basis)
                if rem:continue
                sol^=base_xor
                avail=[w for w,u in enumerate(uses) if pre[w] in (0,full) and u[bisect.bisect_left(u,s)]>i and not (sol>>(w+43)&1)]
                if avail or num==0:
                    findings.append(dict(src=s,dst=i,op=now[0],controls=list(ctr),mask=sol,free=avail,ones=[w for w in avail if pre[w]]))
                    num+=1
                if avail:break
    return findings


def check(records,n,seed):
    gates,uses=chart(n,seed);full=(1<<n)-1;hits=[]
    for r in records:
        src,dst=gates[r['src']][2],gates[r['dst']];v=full if r['mask']>>86 else 0
        for w in range(43):
            if r['mask']>>w&1:v^=src[w]
            if r['mask']>>(43+w)&1:v^=dst[2][w]
        f=next(target for c,target,exclude in options(r['dst'],dst,full) if list(c)==r['controls'])
        if v!=f:continue
        r['free']=[w for w in r['free']if src[w]==(full if w in r['ones'] else 0)]
        hits.append(r)
    return hits


def schedules(records):
    # Every treatment here replaces a true unconditional paid gate, hence unit weight.
    last=0;chosen=[]
    for e in sorted(records,key=lambda u:(u['dst'],-u['src'])):
        if e['src']>last:chosen.append(e);last=e['dst']
    return chosen


if __name__=='__main__':
    window=int(sys.argv[1]) if len(sys.argv)>1 else 55
    proposals=collect(4096,238401,window);print('first panel',len(proposals),'window',window,flush=True)
    # Validate in batches on a fresh stratified shot panel, including fixed trailing-zero cases.
    hits=check(proposals,16384,398127);free=[r for r in hits if r['free']];a=schedules(hits);b=schedules(free)
    out=dict(window=window,hits=hits,one_spare_schedule=a,existing_spare_schedule=b)
    (HERE/f'cache_{window}.json').write_text(json.dumps(out,indent=1)+'\n')
    print('validated',len(hits),'zero spare consumers',len(free),'nonoverlapping one spare',len(a),'nonoverlapping existing',len(b),flush=True)
