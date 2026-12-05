"""Certify the best of all 14! signed-row orders by subset DP and CEGAR.

For a processed-row subset, the arithmetic state is independent of order.
Widths on a subset of inputs give a lower bound. Each proposed best path is
checked on the whole input domain; violating inputs refine all DP edges.
"""
from pathlib import Path
import sys,json,time,argparse
import numpy as np
from numba import njit
W=Path(__file__).resolve().parents[2];P=W/'out/builder';sys.path.insert(0,str(P))
from outer_arithmetic import plan
ap=argparse.ArgumentParser();ap.add_argument('--max-qubits',type=int,default=58);args=ap.parse_args()
start=time.time();R=np.load(P/'factored_phase_derivative.npy',mmap_mode='r')
d=np.load(P/'factored_phase_coordinate.npy',mmap_mode='r');N=len(R);mask=(1<<21)-1
xs=np.arange(1,N+1,dtype=np.uint64);e=np.floor(np.log2(xs)).astype(np.uint64)
norm=xs<<(21-e);aa=((norm>>14)&127)|(((e&1)^1)<<7)
rows=json.loads((P/'model_data.json').read_text())['rows']
initial=(2*np.array([r['intercept_low']+37504 for r in rows],np.int64)[aa])&mask
increments=np.empty((14,N),np.int32)
for i in range(14):
    sh=13-i;v=(2*R+(1<<(sh-1) if sh else 0))>>sh
    increments[i]=((1-2*((d>>i)&1))*v).astype(np.int32)
del xs,e,norm,aa
prices=np.zeros((22,18,12),np.int16)
for n in range(1,22):
    for m in range(1,min(n,17)+1):
        for k in range(1,12):prices[n,m,k]=plan(n,m,k)['toffoli']

@njit
def update_widths(initial,deltas,widths):
    count=len(initial);states=np.empty((16384,count),np.int32);states[0]=initial
    for subset in range(1,16384):
        bit=0;low=subset&-subset
        while (1<<bit)!=low:bit+=1
        previous=subset^low
        for x in range(count):states[subset,x]=(states[previous,x]+deltas[bit,x])&2097151
    for subset in range(16383):
        for bit in range(14):
            if subset>>bit&1:continue
            if widths[subset,bit]==21:continue
            after=subset|(1<<bit);difference=0
            for x in range(count):
                difference|=states[subset,x]^states[after,x]
                if difference&(1<<20):break
            top=0
            while difference:top+=1;difference>>=1
            widths[subset,bit]=max(widths[subset,bit],top)
    return widths

@njit
def dp(widths,budget,prices):
    score=np.full(16384,1000000,np.int32);score[0]=0
    parent=np.full(16384,-1,np.int8)
    for subset in range(16383):
        pending=((subset>>2)&1)!=((subset>>3)&1)
        for bit in range(14):
            if subset>>bit&1:continue
            after=subset|(1<<bit);top=widths[subset,bit];n=top-int(bit==13)
            m=min(n,17 if bit==13 else 5+bit)
            extras=2 if bit in (2,3) else int(pending)+int(bit<2)
            helpers=budget-53-extras
            cost=prices[n,m,helpers] if n>0 else 0
            proposal=score[subset]+cost
            if proposal<score[after]:score[after]=proposal;parent[after]=bit
    return score,parent

rng=np.random.default_rng(722071)
representatives=[]
for a in range(256):
    normalized=(1<<21)+((a&127)<<14)
    representatives.append((normalized>>(1 if a&128 else 2))-1)
samples=set(representatives+list(range(64))+rng.integers(0,N,8192).tolist())
history=[];best=None;widths=np.zeros((16384,14),np.int8)
ids=np.array(sorted(samples),np.int64)
widths=update_widths(initial[ids].astype(np.int32),increments[:,ids],widths)
for iteration in range(5000):
    lower,parent=dp(widths,args.max_qubits,prices)
    subset=16383;order=[]
    while subset:
        bit=int(parent[subset]);assert bit>=0;order.append(bit);subset^=1<<bit
    order.reverse();current=initial.copy();subset=0;records=[];new=[];actual=0
    for bit in order:
        after=(current+increments[bit])&mask
        difference=current^after;top=int(np.bitwise_or.reduce(difference)).bit_length()
        tested=int(widths[subset,bit]);n=top-int(bit==13);m=min(n,17 if bit==13 else 5+bit)
        pending=bool((subset>>2&1)^(subset>>3&1))
        extras=2 if bit in [2,3] else int(pending)+int(bit<2)
        helpers=args.max_qubits-53-extras;cost=plan(n,m,helpers)['toffoli'] if n else 0
        if top>tested:
            witnesses=np.flatnonzero(difference&(1<<(top-1)))
            for witness in witnesses[np.linspace(0,len(witnesses)-1,min(32,len(witnesses)),dtype=int)]:
                witness=int(witness)
                if witness not in samples:new.append(witness);samples.add(witness)
        widths[subset,bit]=top
        records.append(dict(row=bit,changed_top=top,adder_width=n,operand_width=m,
                            helpers=helpers,toffoli=cost,subset_before=subset,sampled_top=tested))
        actual+=cost;current=after;subset|=1<<bit
    row=dict(iteration=iteration,samples=len(samples),lower_bound=int(lower[-1]),
             checked_path_cost=actual,new_witnesses=[i+1 for i in new],order=order)
    history.append(row);print('REFINE',json.dumps(row),flush=True)
    candidate=dict(order=order,rows=records,toffoli=actual,label='exact_subset_dp')
    if best is None or actual<best['toffoli']:best=candidate
    (P/f'outer_row_optimal_q{args.max_qubits}_status.json').write_text(json.dumps(dict(status='running',best=best,latest=row,seconds=time.time()-start),indent=2)+'\n')
    if actual==int(lower[-1]):break
    if new:
        for lo in range(0,len(new),256):
            ids=np.array(new[lo:lo+256],np.int64)
            widths=update_widths(initial[ids].astype(np.int32),increments[:,ids],widths)
else:raise RuntimeError('refinement limit reached without an optimum certificate')
result=dict(evidence='partial-check exact minimum over all 14! row orders in this fixed arithmetic/helper family; lower-bound subset DP equals independently checked full-domain upper bound',
            inputs=N,row_orders=87178291200,max_qubits=args.max_qubits,best=best,
            sample_input_indices=[j+1 for j in sorted(samples)],history=history,seconds=time.time()-start)
(P/f'outer_row_optimal_q{args.max_qubits}.json').write_text(json.dumps(result,indent=2)+'\n')
np.save(P/f'outer_row_optimal_q{args.max_qubits}_dp_cost.npy',lower)
(P/f'outer_row_optimal_q{args.max_qubits}_status.json').write_text(json.dumps(dict(status='complete',best=best,lower_bound=int(lower[-1]),seconds=time.time()-start),indent=2)+'\n')
print('COMPLETE',best['toffoli'],result['seconds'],flush=True)
