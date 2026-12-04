"""Test root/seed LSB repairs and relaxed angle feasibility under each cheap rounding rule."""
from model import *
from scipy.optimize import linprog
from fit import word_features,evaluate

def old_features(x,v,k,m):
 w=phase_word(v,2*m,k);F,_=word_features(w,k,38);e=phase(w,k).astype(np.longdouble)/2**62-1/np.sqrt(x.astype(np.longdouble));e-=np.rint(e)
 extra=evaluate(k,k,k,k,w,F,FIT['new_rotation']).astype(float)
 # Give LP extra freedom, including an independent global coefficient.
 return np.column_stack([F,extra]),np.asarray(e*2**40,float),np.asarray(np.ldexp(1/np.sqrt(x.astype(np.longdouble)),-24)*2**40,float)
def policy(v,h,k,d,se,i,rule):
 q,u,l,old=components(None,v,h,k,d,se,i);par=d>>8&1
 new=[old,u,u^q^par^1,l,l^q^par^1,1-q,q,np.ones_like(q),np.zeros_like(q)][rule]
 return (1-2*q)*(new-old)
def run():
 z=np.load(HERE/'critical.npz');critical=np.union1d(z['xp'],z['xm']).astype(np.int64)
 rng=np.random.default_rng(6281);x=np.unique(np.concatenate([critical,rng.integers(1,LIM+1,24000)]))
 v,h,k,d,se,m=inputs(x)
 acc=np.array([truth(x,v,k,m+i)[0]<1 for i in range(-2,3)])
 ids=np.arange(len(x));allrows=[];lp=[]
 for i in range(8):
    for rule in range(1,9):
      delta=policy(v,h,k,d,se,i,rule);mm=m+delta
      ok=acc[delta+2,ids];rr=dict(row=i,rule=rule,fail_count_initial_sample=int(np.count_nonzero(~ok)))
      for name,direction in [('seed_lsb',1-2*(se&1)),('numerator_lsb',1-2*(mm&1))]:
        yes=acc[2+delta+direction,ids]
        dead=np.count_nonzero(~(yes|ok));conflicts=[]
        for groups in (v,v>>6):
            bad0=set(int(t) for t in groups[~ok]);bad1={int(t) for t in groups[~yes]}
            conflicts.append(len(bad0 & bad1))
        rr[name]=dict(both_settings_fail=int(dead),conflicting_root_count_sample=conflicts[0],conflicting_64row_count_sample=conflicts[1])
      allrows.append(rr)
 (HERE/'repair.json').write_text(json.dumps(allrows,indent=1))
 for nm in ('seed_lsb','numerator_lsb'):
    print(nm,sorted([(r[nm]['both_settings_fail'],r[nm]['conflicting_root_count_sample'],r['row'],r['rule']) for r in allrows])[:4],flush=True)
 # Add tight rows from both directions to obtain valid upper bounds on continuous margin.
 for r in sorted(allrows,key=lambda z:z['fail_count_initial_sample'])[:12]:
    i,rule=r['row'],r['rule'];dd=policy(v,h,k,d,se,i,rule);F,er,tol=old_features(x,v,k,m+dd)
    rank=np.argsort(tol-np.abs(er),kind='stable')[:3200];mat=np.r_[F[rank],-F[rank]]
    costlim=np.r_[tol[rank]-er[rank],tol[rank]+er[rank]]
    aa=np.column_stack([mat,np.ones(len(mat))]);obj=np.r_[np.zeros(F.shape[1]),-1]
    result=linprog(obj,A_ub=aa,b_ub=costlim,bounds=(None,None),method='highs')
    lp.append(dict(row=i,rule=rule,success=result.success,upper_bound_margin_units40=float(-result.fun) if result.success else None))
    print('LP',lp[-1],flush=True)
 (HERE/'lp.json').write_text(json.dumps(lp,indent=2))
if __name__=='__main__':run()
