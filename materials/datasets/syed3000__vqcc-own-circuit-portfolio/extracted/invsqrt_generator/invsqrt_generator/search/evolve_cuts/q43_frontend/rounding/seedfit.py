"""Fit table with native seeds, optional seed XOR, and an existing shared bit signal per tile."""
from guard_interp import *
import argparse

def best_for_width(F,margin):
  m=np.load(HERE/'interpolate_margins.npz')['margins']
  allrows=[];global_keys=set()
  for g in range(64):
    v=np.arange(64*g,64*g+64);a0=int(A[g]);s0=int(B[g]);scale=2**(F-1)
    aa=np.arange(max(0,int((a0-7)*scale)),min((1<<(12+F))-1,int((a0+7)*scale))+1)
    ss=np.arange(max(0,int((s0-8)*scale)),min((1<<(6+F))-1,int((s0+8)*scale))+1)
    disp_s=disp(ss[:,None],v[None,:]);best={};fallback=None
    for a in aa:
      ds=((a+disp_s)>>F)*2
      steps=ds-D[v];mi=m[v[None,:],np.clip(steps,-4,4)+4].copy();mi[np.abs(steps)>4]=-(1<<60)
      oracle=mi.max(2).min(1);valid=np.flatnonzero(oracle>=margin)
      for j in valid:
         dd=ds[j];seed=seedfull(v,dd)//2;ms=mi[j];native=int(ms[:,2].min())
         sl=int(ss[j]);row_cost=abs(a-a0*scale)+abs(sl-s0*scale)
         def check(key,off,wires):
            ys=ms[np.arange(64),off+2];mn=int(ys.min())
            if mn<margin:return
            ranking=(sum(wires),wires[1],-mn,row_cost)
            if key not in best or ranking<best[key][0]:
                best[key]=(ranking,dict(A=int(a),S=sl,signal=key,margin_units64=mn,fields=list(wires),seed_changes=int(np.count_nonzero(off))))
         if native>=margin:
             check('native',np.zeros(64,np.int64),(0,0))
             continue
         raw=[('one',np.ones(64,np.int64))]
         for n,base,nbit in [('v',v,6),('class',v*(v+1)//2,3),('D',dd,13),('seed',seed,5)]:
            raw.extend((f'{n}{i}',(base>>i)&1) for i in range(nbit))
         for nm,bit in raw:
            for invert in (0,1):
                bit2=bit^invert
                if not np.any(bit2):continue
                sig=nm+('!' if invert else '')
                for q in range(2):
                    off=bit2*(1-2*((seed>>q)&1))*(1<<q)
                    check(f'xor{q}:{sig}',off,(int(nm!='one'),1))
                for sign in (1,-1):
                    check(f'add{sign}:{sig}',bit2*sign,(int(nm!='one'),2))
    allrows.append(best);global_keys.update(best)
  sol=[]
  for key in sorted(global_keys):
    picks=[r['native'][1] if 'native' in r else (r[key][1] if key in r else None) for r in allrows]
    accepted=[p for p in picks if p]
    sol.append((sum(p is None for p in picks),sum(p['signal']!='native' for p in accepted),-min((p['margin_units64'] for p in accepted),default=0),key))
  sol.sort()
  picks=[r['native'][1] if 'native' in r else (min(r.values(),key=lambda x:x[0])[1] if r else None) for r in allrows]
  res=dict(F=F,target_margin=margin,global_best=sol[:12],uncovered=[g for g,z in enumerate(picks) if z is None],best=picks)
  (HERE/f'seedfit_f{F}_{margin}.json').write_text(json.dumps(res,indent=1,default=int))
  print(F,margin,'global',sol[:3],'per-tile uncovered',res['uncovered'],'signals',[(g,z['signal']) for g,z in enumerate(picks) if z and z['signal']!='native'],flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('F',type=int);p.add_argument('margin',type=int);a=p.parse_args();best_for_width(a.F,a.margin)
