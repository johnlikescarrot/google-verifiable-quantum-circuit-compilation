"""Feasibility of a root12 frontend with an even coefficient and independently refitted root seeds."""
from model import *
def run():
    se0=np.asarray(TABLE['seed_full'],np.int64)//2
    possible=np.ones((4096,2,9),bool)
    decisions=np.full((4096,2,9),LIM+1,np.int64)
    seed_offsets=np.arange(-4,5)
    for first in range(1,LIM+1,CHUNK):
        x=np.arange(first,min(first+CHUNK,LIM+1));v,h,k,d,se,m=inputs(x)
        active=(d&1)!=0;x,v,h,k,d,se,m=[u[active] for u in (x,v,h,k,d,se,m)]
        if not len(x):continue
        for ei,step in enumerate((-1,1)):
            mm=((prod(d+step,se,h,0,True)+8192)&16383)-8192
            for oi,off in enumerate(seed_offsets):
                live=possible[v,ei,oi]
                if not np.any(live):continue
                xx=x[live];vv=v[live]
                physical=((prod(d[live]+step,se[live]+off,h[live],0,True)+8192)&16383)-8192
                er,_=truth(xx,vv,k[live],physical)
                bad=er>=1
                if np.any(bad):
                    vb=vv[bad];possible[vb,ei,oi]=False
                    np.minimum.at(decisions[:,ei,oi],vb,xx[bad])
    np.savez_compressed(HERE/'even_options.npz',D=D,seed=se0,offsets=seed_offsets,
                         steps=np.array([-1,1]),feasible=possible,
                         first_host_failing_x=decisions)
    records=[dict(v=v,D=int(D[v]),seed_original=int(se0[v]),
                  directions={str(step):[int(off) for oi,off in enumerate(seed_offsets) if possible[v,ei,oi]]
                              for ei,step in enumerate((-1,1))} if D[v]&1 else {'0':[0]})
             for v in range(4096)]
    (HERE/'even_options.json').write_text(json.dumps(records,separators=(',',':')))
    odd=np.flatnonzero(D&1);bad=odd[~possible[odd].any(axis=(1,2))]
    sta=dict(odd_roots=int(len(odd)),infeasible_roots=int(len(bad)),
             first_infeasible=bad[:30].tolist(),
             fixed_floor_failures=int((~possible[odd,0,4]).sum()),
             fixed_ceil_failures=int((~possible[odd,1,4]).sum()),
             best_per_root_no_seed_failures=int((~possible[odd,:,4].any(axis=1)).sum()),
             immutable_baseline_angle_table=FIT['phase_sha256'])
    print(sta);(HERE/'even.json').write_text(json.dumps(sta,indent=2))
    if len(bad):
        v=int(bad[0]);print('first certificate',v,decisions[v].tolist())
        (HERE/'even_first_counterexample.json').write_text(json.dumps(dict(v=v,first_failing_x=decisions[v].tolist(),seed_offsets=seed_offsets.tolist()),indent=2))
if __name__=='__main__':run()
