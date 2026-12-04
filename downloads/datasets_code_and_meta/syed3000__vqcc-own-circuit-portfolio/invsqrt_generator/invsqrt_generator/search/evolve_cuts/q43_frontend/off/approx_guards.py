"""Use numerical target and cleanup to admit conditioned suppressions of individual arithmetic gates."""
from approx import *
def test(n,seed,prior=None):
    xs,small,gates,flags=prepare(n,seed,prior=prior)
    candidates=list(flags);out={}
    for i in range(0,len(candidates),32):
        ss=candidates[i:i+32];fs=raw(xs,small,gates,[[j]for j in ss],per_shot=True)
        for row,f in zip(ss,fs):
            gg=next((g for k,_,_,g,_ in gates if k==row),0)
            opts=prior[row] if prior else [(b,s)for b in flags[row]for s in range(2)]
            r=[]
            for b,s in opts:
                if b not in flags[row]:continue
                mask=gg&(flags[row][b] if s else ~flags[row][b])
                if mask.bit_count()>=max(20,n//64) and not f&mask:r.append((b,s))
            if r:out[row]=r
    print('numeric guard shots',n,'sites',len(out),'rules',sum(map(len,out.values())),flush=True);return out
if __name__=='__main__':
    r=test(384,71833)
    if r:r=test(3072,15513,r)
    if r:r=test(12288,25913,r)
    (HERE/'approximate_guards.json').write_text(json.dumps(r,indent=1))
