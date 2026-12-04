"""Independent Gray-code/shortest-path check of all row-order certificates."""
from pathlib import Path
import sys,json,time,hashlib
import numpy as np
from numba import njit
W=Path(__file__).resolve().parents[2];P=W/'out/builder';sys.path.insert(0,str(P))
from outer_arithmetic import plan
start=time.time();certificates=[json.loads((P/f'outer_row_optimal_q{q}.json').read_text()) for q in range(56,63)]
sample=sorted({j-1 for cert in certificates for j in cert['sample_input_indices']})
ids=np.array(sample,np.int64);R=np.load(P/'factored_phase_derivative.npy',mmap_mode='r');d=np.load(P/'factored_phase_coordinate.npy',mmap_mode='r')
xs=np.arange(1,len(R)+1,dtype=np.uint64);e=np.floor(np.log2(xs)).astype(np.uint64)
norm=xs<<(21-e);a=((norm>>14)&127)|(((e&1)^1)<<7)
rows=json.loads((P/'model_data.json').read_text())['rows']
initial=(2*np.array([r['intercept_low']+37504 for r in rows],np.int64)[a])&2097151
increments=np.empty((14,len(R)),np.int32)
for bit in range(14):
    sh=13-bit;v=(2*R+(1<<(sh-1) if sh else 0))>>sh
    increments[bit]=((1-2*((d>>bit)&1))*v).astype(np.int32)

@njit
def gray_widths(initial,deltas):
    widths=np.zeros((16384,14),np.int8);current=initial.copy();previous=0
    for sequence in range(16384):
        subset=sequence^(sequence>>1)
        if sequence:
            changed=subset^previous;bit=0
            while (1<<bit)!=changed:bit+=1
            sign=1 if subset&changed else -1
            for j in range(len(current)):current[j]=(current[j]+sign*deltas[bit,j])&2097151
        for bit in range(14):
            if subset>>bit&1:continue
            mask=0
            for j in range(len(current)):
                mask|=current[j]^((current[j]+deltas[bit,j])&2097151)
                if mask&(1<<20):break
            width=0
            while mask:width+=1;mask>>=1
            widths[subset,bit]=width
        previous=subset
    return widths

widths=gray_widths(initial[ids].astype(np.int32),increments[:,ids]);results=[]
for cert in certificates:
    budget=cert['max_qubits'];distance=[1000000]*16384;distance[0]=0
    for subset in range(16383):
        pending=(subset>>2&1)^(subset>>3&1)
        for bit in range(14):
            if subset>>bit&1:continue
            n=int(widths[subset,bit])-int(bit==13);m=min(n,17 if bit==13 else 5+bit)
            extras=2 if bit in [2,3] else pending+int(bit<2)
            cost=plan(n,m,budget-53-extras)['toffoli'] if n>0 else 0
            after=subset|(1<<bit);distance[after]=min(distance[after],distance[subset]+cost)
    # Recheck every upper-bound edge on all 3,133,452 inputs using a fresh
    # low-word update, including the invariant untouched high portion.
    current=initial.copy();actual=0;subset=0
    for record in cert['best']['rows']:
        bit=record['row'];top=record['changed_top'];n=top-int(bit==13)
        exact=(current+increments[bit])&2097151
        localmask=(1<<top)-1
        trimmed=(current&(~localmask))|((current+increments[bit])&localmask)
        assert np.array_equal(trimmed,exact)
        assert top==int(np.bitwise_or.reduce(current^exact)).bit_length()
        pending=(subset>>2&1)^(subset>>3&1)
        extras=2 if bit in [2,3] else pending+int(bit<2)
        cost=plan(n,min(n,17 if bit==13 else 5+bit),budget-53-extras)['toffoli']
        actual+=cost;current=trimmed;subset|=1<<bit
    assert actual==distance[-1]==cert['best']['toffoli']
    result=dict(outer_budget=budget,universal_row_orders=87178291200,
                exact_minimum_forward_adder_toffoli=actual,
                sample_lower_bound=distance[-1],full_domain_upper_bound=actual)
    results.append(result);print('CERTIFIED',budget,actual,flush=True)
result=dict(evidence='partial-check independent Gray-code truth evaluator and Python DAG shortest path; matching exhaustive full-domain upper bound for every saved order',
            input_domain=3133452,union_sample_inputs=len(ids),certificates=results,
            source_sha256={name:hashlib.sha256((P/name).read_bytes()).hexdigest() for name in ['model_data.json','outer_arithmetic.py']},seconds=time.time()-start)
(P/'outer_row_order_certificates_check.json').write_text(json.dumps(result,indent=2)+'\n')
print('COMPLETE',result['seconds'],flush=True)
