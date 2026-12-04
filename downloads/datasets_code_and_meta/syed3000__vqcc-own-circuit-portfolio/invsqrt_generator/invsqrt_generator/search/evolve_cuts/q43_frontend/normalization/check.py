"""Compare complete original and replacement normalization states and phases on all basis inputs."""
from crt_route import *
import kickmix as km,json,argparse,hashlib

def run(dst,lo,hi,exhaustive=False):
    old=oplines;new=(dst/'invsqrt.kmx').read_text().splitlines()
    first=f'\n{old[hi]}\n{old[hi+1]}\n{old[hi+2]}\n'
    prefix='\n'.join(new).split(first)[0].splitlines()
    assert prefix[:lo-1]==old[:lo-1]
    progs=[km.Circuit('\n'.join(old[:hi])),km.Circuit('\n'.join(prefix))]
    ws=[km.q(i)for i in range(43)]
    checks=0;bad=0;phasebad=0;ex=[]
    xs0=sample().astype(np.uint64);seeds=(77415,)
    groups=(np.arange(i,min(i+32768,3133453),dtype=np.uint64)for i in range(1,3133453,32768))if exhaustive else [xs0]
    for xs in groups:
        original=((xs[None,:]>>np.arange(43,dtype=np.uint64)[:,None])&1).astype(bool)
        dat=[];phase=[]
        for c in progs:
            s=km.Simulator(len(xs),seed=seeds[0]);s.write_across_shots(ws,original);s.do(c);dat.append(s.read_across_shots(ws));phase.append([s.read_shot_phase(i) for i in range(min(32,len(xs)))])
        err=np.any(dat[0]!=dat[1],axis=0);bad+=int(err.sum());phasebad+=sum(a!=b for a,b in zip(*phase));checks+=len(xs)
        if np.any(err):ex=xs[err][:12].tolist();break
    print('inputs',checks,'basis failures',bad,'sign failures',phasebad,'examples',ex,flush=True)
    return dict(inputs=checks,basis_errors=bad,sign_errors=phasebad,examples=ex)
if __name__=='__main__':
    d=H/'crt_even';res=run(d,285,447,'--all' in sys.argv);(d/('exact_prefix.json'if '--all'in sys.argv else 'prefix_smoke.json')).write_text(json.dumps(res,indent=1))
