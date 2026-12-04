# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own bounded final-output loader search using the packaged exact chart engine."""
from pathlib import Path
import argparse
import hashlib
import json
import random
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'runtime/work/c10/narrow/research/joint_loader'))
from bank_frontier import checked_model,raw_functions,serialize,cb
from adaptive_product_bank import FULL
from input_retiring_loader import RetiringChart
from subspace_frontier import independent_complement

def unembed(mask):
    return (mask&4095)|((mask>>13)<<12)

def embed(mask):
    return (mask&4095)|((mask>>12)<<13)

def product_search(functions,targets,products,seconds,seed,leftmask=0):
    n=len(functions)
    text=f'{n} {len(targets)} {products} {10**15} {seed} {seconds}\n'
    text+='\n'.join(hex(v) for v in functions+targets)+'\n64\n'+str(leftmask)+'\n'
    result=subprocess.run([str(HERE/'search/product_search')],input=text,text=True,capture_output=True,check=True,timeout=seconds+15)
    ans=result.stdout.split()
    if not ans or ans[0]!='FOUND':
        return None,{'status':ans[0] if ans else 'EMPTY','trials':int(ans[1]) if len(ans)>1 else 0}
    targetmask=int(ans[2]); factors=list(map(int,ans[3:]))
    columns=[FULL]+functions+[cb.parity_function(left,functions)&right for left in factors for right in functions]
    target=cb.parity_function(targetmask,targets)
    solution=cb.BinarySpan(columns).solve(target)
    assert solution is not None
    constant=bool(solution&1); linear=(solution>>1)&((1<<n)-1);edges=set()
    for j,left in enumerate(factors):
        right=(solution>>(1+n+j*n))&((1<<n)-1)
        for a in cb.bits(left):
            for b in cb.bits(right):
                if a==b:linear^=1<<a
                else:
                    edge=tuple(sorted((a,b)))
                    if edge in edges:edges.remove(edge)
                    else:edges.add(edge)
    plan=cb.factor_polynomial(n,constant,linear,edges)
    assert plan.and_count<=products and plan.evaluate_factored_functions(functions,FULL)==target
    return plan,{'status':'FOUND','trials':int(ans[1]),'left_factors':factors,'targetmask':targetmask}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--certificate',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--seconds',type=float,default=240)
    ap.add_argument('--seed',type=int,default=101)
    ap.add_argument('--products',type=int,default=3)
    args=ap.parse_args();began=time.monotonic();rng=random.Random(args.seed)
    data=json.loads(args.certificate.read_text());cap=data['work_cap'];mode=data['mode']
    model=checked_model();original=raw_functions(False);physical=list(original)
    if mode=='second_framed':physical[3]^=original[2]^(original[1]&(original[2]^original[5]))
    raw=[physical[i] for i in data['fixed_address_slots']]
    work=[physical[i] for i in data['reusable_input_slots']]
    alloutputs=cb.word_functions(model['A'],13)+cb.word_functions(model['stored_slope'],3)
    output_bits=list(range(12))+[13,14,15];outputs=[alloutputs[i] for i in output_bits]
    summaries=data['output_summaries'];loaded=[unembed(s['target_mask']) for s in summaries[:14]]
    prefix=[];frames=0;ands=0;peak=len(work)
    for item in data['steps']:
        kind=item['kind']
        if kind in ('bank','CCX_new_coordinate'):
            work.append(int(item['truth'],16));ands+=item['Toffolis']
        elif kind=='Clifford_zero_dependent_coordinate':
            assert work[item['index']]==int(item['truth'],16);work.pop(item['index'])
        elif kind=='Clifford_frame_then_HMR':
            assert item['old_work']==[hex(t) for t in work]
            work=[int(t,16) for t in item['retained_truths']]
        elif kind=='virtual_affine_product':pass
        elif kind=='XOR_product_existing_coordinate':
            assert work[0]==int(item['old_truth'],16)
            work[0]^=int(item['product_truth'],16);ands+=item['Toffolis']
        else:raise AssertionError(kind)
        peak=max(peak,len(work));prefix.append(item)
        if kind=='Clifford_frame_then_HMR' and item['label']=='retain_complete_output_and_useful_products':
            frames+=1
            if frames==14:break
    assert frames==14
    loaded_truths=[cb.parity_function(m,outputs) for m in loaded]
    targets=[cb.parity_function(m,outputs) for m in independent_complement(loaded,15)]
    attempt=0
    while time.monotonic()-began<args.seconds:
        attempt+=1
        chart=RetiringChart(raw,list(work),list(prefix),cap,rng);chart.ands=ands;chart.peak=peak
        shape='standard' if attempt%2 else 'full'
        assert chart.frame(loaded_truths,cap-1 if shape=='standard' else cap,label='own_final_output_search')
        functions=raw+chart.work
        leftmask=0 if shape=='standard' else (1<<(len(raw)+len(loaded)))-1
        plan,meta=product_search(functions,targets,args.products,min(20,args.seconds-(time.monotonic()-began)),rng.randrange(1<<32),leftmask)
        print(json.dumps({'attempt':attempt,'shape':shape,'width':len(functions),'elapsed':time.monotonic()-began,**meta}),flush=True)
        if plan is None:continue
        truth=plan.evaluate_factored_functions(functions,FULL);mask=cb.BinarySpan(outputs).solve(truth)
        assert mask is not None and cb.BinarySpan(loaded).solve(mask) is None
        try:charge=chart.emit_plan(plan,functions,loaded_truths,truth)
        except AssertionError as err:
            print(json.dumps({'emission_failed':str(err)}),flush=True);continue
        if charge>=summaries[14]['actual_Toffolis']:continue
        loaded.append(mask)
        final_truths=[cb.parity_function(m,outputs) for m in loaded]
        assert chart.frame(final_truths,15,label='v5_retain_complete_output_basis')
        assert chart.work==final_truths
        inverse=cb.BinarySpan(loaded);rows=[]
        for bit in range(15):
            expression=inverse.solve(1<<bit);assert expression is not None
            assert cb.parity_function(expression,chart.work)==outputs[bit];rows.append(expression)
        chart.steps.append(dict(kind='final_output_Clifford_frame',matrix_rows=rows,output_bits=output_bits,Toffolis=0,extra_helpers=0))
        chart.work=list(outputs);variables=raw+chart.work
        i5,i6,i11=raw.index(original[5]),raw.index(original[6]),len(raw)+11
        finish=cb.factor_polynomial(len(variables),True,1<<i6,[(i5,i6),(i5,i11)])
        assert finish.and_count==1 and finish.evaluate_factored_functions(variables,FULL)==alloutputs[12]
        chart.steps.append(dict(kind='CCX_new_coordinate',inputs=[hex(v) for v in variables],truth=hex(alloutputs[12]),plan=serialize(finish),Toffolis=1))
        chart.ands+=1;chart.work.append(alloutputs[12]);chart.peak=max(chart.peak,16)
        reorder=[1<<i for i in range(12)]+[1<<15,1<<12,1<<13,1<<14]
        chart.steps.append(dict(kind='final_output_Clifford_frame',matrix_rows=reorder,output_bits=list(range(16)),Toffolis=0,extra_helpers=0))
        new_summaries=summaries[:14]+[dict(output_index=14,target_mask=embed(mask),planned_products=plan.and_count,actual_Toffolis=charge,plan=serialize(plan),inputs=[hex(v) for v in functions],search={'status':'OWN_FINAL_OUTPUT_RESYNTHESIS',**meta},work_after=cap)]+summaries[15:]
        result=dict(data);result.update(Toffolis=chart.ands,work_peak=chart.peak,complete_peak=data['complete_other_owner_count']+chart.peak,loaded_output_masks=[embed(m) for m in loaded]+[1<<12],current_work_truths=[hex(v) for v in alloutputs],steps=chart.steps,output_summaries=new_summaries,constructor_variant='own_final_output_resynthesis',tail_resynth_source=str(args.certificate),tail_resynth_source_sha256=hashlib.sha256(args.certificate.read_bytes()).hexdigest(),tail_resynth_tool_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),tail_resynth_seed=args.seed)
        args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps({'status':'MATHEMATICAL_CERTIFICATE_CANDIDATE','Toffolis':chart.ands,'out':str(args.out)}),flush=True);return
    print(json.dumps({'status':'BOUNDED_NO_IMPROVEMENT','seconds':time.monotonic()-began,'attempts':attempt}),flush=True)

if __name__=='__main__':main()
