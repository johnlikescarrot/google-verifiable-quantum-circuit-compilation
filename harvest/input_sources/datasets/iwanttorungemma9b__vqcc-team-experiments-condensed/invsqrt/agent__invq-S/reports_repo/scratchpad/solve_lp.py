import sys, json, math, time
import numpy as np
from scipy.optimize import linprog
from fractions import Fraction

sys.path.insert(0,'/home/user/work/bundle/sol_decomp/builder')
import numeric_model as nm

MAXX=3133452
base_phase_arr=np.load('/home/user/work/out/scratchpad/base_phase_u64.npy')
target_arr=np.load('/home/user/work/out/scratchpad/target_u64.npy')
tol_arr=np.load('/home/user/work/out/scratchpad/tol_u64.npy')

md=json.load(open('/home/user/work/bundle/sol_decomp/builder/model_data.json'))
base_half=np.array([float(Fraction(a)) for a in md['arbitrary_rotation_half_turns']])  # half-turns

_D=nm.load_data()
_K2,_R0,_Y0,_H,_sign,_flags=_D[1],_D[2],_D[3],_D[4],_D[5],_D[6]

def features_bits(xs):
    xs=np.asarray(xs,dtype=np.uint64)
    codes,_=nm.features(xs,_K2,_R0,_Y0,_H,_sign,_flags)
    F=np.empty((len(xs),41),dtype=np.float64)
    for j in range(41):
        F[:,j]=((codes >> np.uint64(40-j)) & np.uint64(1)).astype(np.float64)
    return F

def int64diff_scalar(x):
    bp=int(base_phase_arr[x-1]); tg=int(target_arr[x-1])
    d=(bp-tg)&((1<<64)-1)
    if d>=(1<<63): d-=(1<<64)
    return d

SCALE=1e12
def Dref_pico(x):
    return float(int64diff_scalar(x))*SCALE/(1<<64)
def tol_pico(x):
    return float(tol_arr[x-1])*SCALE/(1<<64)

# batch Dref
def Dref_pico_batch(start,end):
    # start,end 1-based half-open x range
    bp=base_phase_arr[start-1:end].astype(np.int64)
    tg=target_arr[start-1:end].astype(np.int64)
    # signed diff via uint
    d=(base_phase_arr[start-1:end-1].astype(np.uint64)-target_arr[start-1:end-1].astype(np.uint64)).astype(np.uint64)
    uf=d.astype(np.float64)
    signed=np.where(uf>=(1<<63), uf-(1<<64), uf).astype(np.float64)
    return signed*SCALE/(1<<64)
def tol_pico_batch(start,end):
    return tol_arr[start-1:end-1].astype(np.float64)*SCALE/(1<<64)

def build_constraints(xs):
    xs=np.asarray(xs,dtype=np.int64)
    F=features_bits(xs.astype(np.uint64))
    K=len(xs)
    dr=Dref_pico_batch(int(xs[0]), int(xs[-1])+1) if (xs[-1]-xs[0]+1==len(xs) and xs[0]>=1) else np.array([Dref_pico(int(x)) for x in xs])
    # robust: if not contiguous, compute per
    if not (xs[-1]-xs[0]+1==len(xs)):
        dr=np.array([Dref_pico(int(x)) for x in xs],dtype=np.float64)
        to=np.array([tol_pico(int(x)) for x in xs],dtype=np.float64)
    else:
        to=tol_pico_batch(int(xs[0]), int(xs[-1])+1)
    A=np.empty((2*K,43),dtype=np.float64)
    b=np.empty(2*K,dtype=np.float64)
    A[:K,:41]=0.5*F
    A[:K,41]=1.0
    A[:K,42]=1.0
    b[:K]=to-dr
    A[K:,:41]=-0.5*F
    A[K:,41]=-1.0
    A[K:,42]=1.0
    b[K:]=to+dr
    return A,b

# initial subset
idx_set=set()
prev_tight=[161,198,200,222,644,3977,12673,13695,52229,54778,58270,233129,245849,811088,835671,851985,869138,876464,876528,983396,1957852,2072536,2157629,2226559,2348855,2380722,2392131,2474113,2484492,2486670,2539009,2539011,2539139,2539141,2925830,3001932,3046270,3055684,3055941,3063147,3079485,3099851]
for x in prev_tight: idx_set.add(x)
# small margin 500
diff64=(base_phase_arr.astype(np.int64)-target_arr.astype(np.int64))
mrg=tol_arr.astype(np.int64)-np.abs(diff64)
for i in np.argsort(mrg)[:500]: idx_set.add(int(i+1))
idx_set.add(1); idx_set.add(MAXX)
rng=np.random.default_rng(1)
for e in rng.choice(MAXX, size=2000, replace=False): idx_set.add(int(e)+1)
idx_list=sorted(idx_set)
print('initial constraints', len(idx_list))

c=np.zeros(43); c[42]=-1.0
lb=[-1e7]*41 + [-1e9, 0.0]
ub=[1e7]*41 + [1e9, 1e6]
bounds=list(zip(lb,ub))

opts={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9,
      'ipm_optimality_tolerance':1e-10,'presolve':True}

passno=0
best=None
while True:
    passno+=1
    t0=time.time()
    A,b=build_constraints(idx_list)
    res=linprog(c, A_ub=A, b_ub=b, bounds=bounds, method='highs', options=opts)
    print('pass',passno,'status',res.status,res.message,'m_pico=',res.x[42],'time',round(time.time()-t0,1))
    print('  m_turns=',res.x[42]/SCALE,'bias_turns=',res.x[41]/SCALE)
    if not res.success:
        print(res); break
    dtheta_pico=res.x[:41].copy()
    bias_pico=res.x[41]
    m=res.x[42]
    # full-domain check (vectorized)
    t0=time.time()
    maxviol=0.0; maxidx=0
    top=[]
    CH=100000
    for s in range(1,MAXX+1,CH):
        e=min(s+CH-1,MAXX)
        xs=np.arange(s,e+1,dtype=np.uint64)
        F=features_bits(xs)
        dr=Dref_pico_batch(s,e+1)
        to=tol_pico_batch(s,e+1)
        residual=dr + bias_pico + 0.5*(F @ dtheta_pico)
        viol=np.abs(residual) - (to - m)
        local_idx=int(np.argmax(viol))
        if viol[local_idx]>maxviol:
            maxviol=float(viol[local_idx]); maxidx=s+local_idx
        # top 10
        kk=min(10,len(viol))
        part_idx=np.argpartition(viol,-kk)[-kk:]
        for li in part_idx:
            top.append((int(s+li), float(viol[li])))
    top.sort(key=lambda z:-z[1])
    print('  full check', round(time.time()-t0,1),'maxviol_pico=',maxviol,'at x',maxidx,'m_pico',m)
    print('  top', top[:5])
    # max abs delta half-turn
    print('  max abs dtheta (half-turn)=', float(np.max(np.abs(dtheta_pico)))/1e12)
    if maxviol <= 1e-6:
        print('CONVERGED within numerical.')
        best=res
        np.save('/home/user/work/out/scratchpad/lp_last_solution.npy', res.x)
        break
    # add violators
    added=0
    for xidx,_ in top[:10]:
        if xidx not in idx_set:
            idx_set.add(xidx); idx_list.append(xidx); added+=1
    if maxidx not in idx_set:
        idx_set.add(maxidx); idx_list.append(maxidx); added+=1
    print('  added',added,'size',len(idx_list))
    np.save('/home/user/work/out/scratchpad/lp_last_solution.npy', res.x)
    if passno>50:
        break

# save
sol=res.x if best is not None else np.load('/home/user/work/out/scratchpad/lp_last_solution.npy')
np.save('/home/user/work/out/scratchpad/lp_solution_pico.npy', sol)
dtheta_half=sol[:41]/1e12
bias_turns=sol[41]/SCALE
m_turns=sol[42]/SCALE
new_half=base_half + dtheta_half
out={'m_pico':float(sol[42]),'m_turns':float(m_turns),'bias_turns':float(bias_turns),
     'min_delta_half':float(dtheta_half.min()),'max_delta_half':float(dtheta_half.max()),
     'max_abs_delta_half':float(np.max(np.abs(dtheta_half))),
     'num_passes':passno,'num_constraints':len(idx_list)}
json.dump(out, open('/home/user/work/out/scratchpad/lp_summary2.json','w'), indent=2)
# save new angles (half-turns) as strings via Fraction? We'll store floats formatted with enough precision using repr.
# Save as list of strings of Fraction approximated? We need exact-ish for KMB. Use repr of Fraction from float? Better use decimal with 40 digits.
from decimal import Decimal, getcontext
getcontext().prec=50
angle_strs=[format(Decimal(str(float(x))),'f') for x in new_half]  # not ideal
# Instead save pico solution to convert later precisely from rounded fractions.
json.dump({'base_half':[str(Fraction(str(x))) for x in base_half],
           'delta_half': [repr(float(x)) for x in dtheta_half],
           'new_half': [repr(float(x)) for x in new_half]}, 
          open('/home/user/work/out/scratchpad/angles_out.json','w'), indent=2)
print(json.dumps(out,indent=2))
print('new angles sample', new_half[:5])
