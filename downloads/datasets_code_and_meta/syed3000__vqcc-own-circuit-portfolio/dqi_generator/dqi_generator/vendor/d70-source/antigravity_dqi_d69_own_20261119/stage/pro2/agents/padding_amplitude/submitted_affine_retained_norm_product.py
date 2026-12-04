# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""One explicit product across the two actual affine source-norm epochs.

This distinct successor leaves the frozen affine-only whole builder unchanged.
The actual submitted caller has865 resident qubits. A single product bit is
kept across the already-owned24-helper affine call, for a real Q890 ceiling.
Both old and new bounded natives are priced after the unchanged retain pass.
"""
from pathlib import Path
import hashlib
import io
import json
import random
import subprocess
import sys
import time

import submitted_d56_affine_only_builder as Affine

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NOTICE=Path(__file__).read_text().splitlines()[0][2:]
AFFINE_SHA='28fef941c5397112c23994da9bfe1868688d8c09d6556143f9d7cb5be67b37eb'
RETAIN_SHA='7e33360ca205edd2e6bf1ce11953ba5086b480a4cc102686c348d05d6f2a5565'
HMRS=(20261116195931,20261116195932)


def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def mul(a,b):
    result=0
    while b:
        if b&1:result^=a
        b>>=1;a<<=1
        if a&4096:a^=0x1053
    return result


def multiply24(a,b):
    x,y,u,v=a&4095,a>>12,b&4095,b>>12
    p=mul(y,v)
    return (mul(x,u)^mul(2048,p))|((mul(x,v)^mul(y,u)^p)<<12)


def inverse24(a):
    if not a:return 0
    out,x,n=1,a,(1<<24)-2
    while n:
        if n&1:out=multiply24(out,x)
        x=multiply24(x,x);n>>=1
    assert multiply24(a,out)==1
    return out


def make_owner(env,original,events=None,capture=False):
    """Retain one literal rank-one term; every other operation is the owner."""
    import tower_inverse as Tower
    from field_tensor import accumulate_product,parity_pivot
    from quantum_reciprocal import xor_linear
    arithmetic=env.key.P.Seam.Div.A
    terms=Tower.kernel(12);chosen=terms[0]
    assert len(terms)==42
    def owned(builder,source,targets=(),constant_mask=None,delta=arithmetic.DEFAULT_DELTA):
        resident=builder.num_allocated_qubits
        assert resident<=865,'This one-bit owner needs the actual865-resident affine ABI.'
        start=builder.T if isinstance(builder,env.Count) else None
        original_init,original_erase=arithmetic.init_norm,arithmetic.erase_norm
        pending=[];observations=[];calls=0;erased=0
        def norm(b,left,right,d):
            nonlocal calls
            assert b is builder and len(left)==len(right)==12
            assert tuple(left)==tuple(source[:12]) and tuple(right)==tuple(source[12:]) and d==delta
            calls+=1;assert calls<=2
            target=b.alloc_qubits(12)
            a,c,output=chosen
            if calls==1:
                held=b.alloc_qubits(1)
                x=parity_pivot(b,left,a);y=parity_pivot(b,right,c)
                b.init_and(x,y,held[0])
                parity_pivot(b,right,c);parity_pivot(b,left,a)
                pending.append(dict(held=held,left=tuple(left),right=tuple(right),delta=d))
            else:
                assert len(pending)==1
                held=pending[0]['held']
            accumulate_product(b,left,right,target,terms[1:])
            for i in range(12):
                if output>>i&1:b.cx(held[0],target[i])
            lc,rc=Tower.norm_columns(12,d)
            xor_linear(b,left,target,lc);xor_linear(b,right,target,rc)
            if capture:observations.append(dict(stage='source_norm_'+str(calls),
                circuit=b.finish_circuit(),norm=list(target),held=list(held),source=list(source)))
            return target
        def erase(b,left,right,target,d):
            nonlocal erased
            assert b is builder and calls==2 and len(pending)==1
            row=pending.pop()
            assert (tuple(left),tuple(right),d)==(row['left'],row['right'],row['delta'])
            original_erase(b,left,right,target,d)
            a,c,_=chosen;x=parity_pivot(b,left,a);y=parity_pivot(b,right,c)
            b.del_and(x,y,row['held'][0]);b.free(row['held'])
            parity_pivot(b,right,c);parity_pivot(b,left,a)
            erased+=1
        arithmetic.init_norm,arithmetic.erase_norm=norm,erase
        try:original(builder,source,targets,constant_mask,delta)
        finally:arithmetic.init_norm,arithmetic.erase_norm=original_init,original_erase
        assert calls==2 and erased==1 and not pending and builder.num_allocated_qubits==resident
        item=dict(target_count=len(targets),entry_resident_Q=resident,held_term=list(chosen),
            actual_source_ids=[q.id for q in source],norm_epochs=calls,
            actual_T=builder.T-start if start is not None else None,raw_static_saving_T=1)
        if capture:item['observations']=observations
        if events is not None:events.append(item)
    return owned


def build(env,target_count,new,capture=False):
    assert target_count in (2,4)
    arithmetic,make_affine=Affine.retarget(env)
    b=env.km.CircuitBuilder();b.set_max_qubits(890)
    data=b.create_quantum_register(865,'actual_submitted_affine_865_context')
    source=data[:24];targets=[data[24*(i+1):24*(i+2)] for i in range(target_count)]
    masks=[b.create_classical_register(24,f'actual_affine_target_mask_{i}') for i in range(target_count)]
    constant=b.create_classical_register(24,'actual_affine_constant_mask')
    context=b.create_classical_register(865,'actual_affine_context_phase')
    helper_mask=b.create_classical_register(25,'actual_affine_opaque_helper_masks')
    affine_events=[];events=[]
    original=make_affine(affine_events,capture=False)
    function=make_owner(env,original,events,capture) if new else original
    dirty=b.alloc_bits(96);b.bit_store(dirty,True);b.free(dirty)
    function(b,source,tuple(zip(targets,masks)),constant)
    first=b.finish_circuit()
    b.cz(context,data)
    helper=b.alloc_qubits(25)
    for i in range(25):b.init_and(data[13+i],data[509+i],helper[i])
    b.cz(helper_mask,helper)
    for i in reversed(range(25)):b.del_and(data[13+i],data[509+i],helper[i])
    b.free(helper)
    body=b.finish_circuit();expected=252 if new else 253
    assert body.operation_statistics().num_toffoli_like-25==expected and body.num_qubits==890
    assert b.num_allocated_qubits==865
    return dict(circuit=body,prefix=first,data=data,source=source,targets=targets,masks=masks,
        constant=constant,context=context,helper_masks=helper_mask,events=events,T=expected,
        source_norm_epochs=events[0]['observations'] if new and capture else [])


def native(env,target_count):
    km,np=env.km,__import__('numpy')
    old=build(env,target_count,False);new=build(env,target_count,True,True)
    cases=[0,1,2,4095,4096,16777215,2117|(1391<<12),3241|(301<<12)]
    cases=[(value,caller) for value in cases for caller in (0,1)]
    rng=random.Random(20261116195911+target_count)
    before=np.asarray([[bool(rng.getrandbits(1)) for _ in cases] for _ in range(865)],dtype=bool)
    for j,(value,caller) in enumerate(cases):
        before[:24,j]=[bool(value>>k&1) for k in range(24)];before[864,j]=bool(caller)
    masks=[np.asarray([[bool(rng.getrandbits(1)) for _ in cases] for _ in range(24)],dtype=bool) for _ in range(target_count)]
    constant=np.asarray([[bool(rng.getrandbits(1)) for _ in cases] for _ in range(24)],dtype=bool)
    context=np.asarray([[bool(rng.getrandbits(1)) for _ in cases] for _ in range(865)],dtype=bool)
    helper=np.asarray([[bool(rng.getrandbits(1)) for _ in cases] for _ in range(25)],dtype=bool)
    phase=np.logical_xor.reduce(before&context,axis=0)
    phase^=np.logical_xor.reduce(before[13:38]&before[509:534]&helper,axis=0)
    for j,(value,_) in enumerate(cases):
        inverse=inverse24(value)
        phase[j]^=bool(sum(int(constant[k,j])*(inverse>>k&1) for k in range(24))&1)
        for i in range(target_count):
            target=sum(int(before[24*(i+1)+k,j])<<k for k in range(24))
            quotient=multiply24(target,inverse)
            phase[j]^=bool(sum(int(masks[i][k,j])*(quotient>>k&1) for k in range(24))&1)
    checks=[];retained=[];native_receipts=[]
    def simulate(built,body):
        sim=km.Simulator(batch_size=len(cases),seed=seed)
        sim.use_same_registers_as(built['circuit']);sim.write_across_shots(built['data'],before)
        for reg,value in zip(built['masks'],masks):sim.write_across_shots(reg,value)
        for key,value in [('constant',constant),('context',context),('helper_masks',helper)]:
            sim.write_across_shots(built[key],value)
        sim.do(body);return sim
    for seed in HMRS:
        for label,built in [('affine120_owner',old),('one_extra_norm_product',new)]:
            sim=simulate(built,built['circuit'])
            errors=dict(values=int(np.count_nonzero(sim.read_across_shots(built['data'])^before)),
                masks=sum(int(np.count_nonzero(sim.read_across_shots(reg)^value)) for reg,value in
                    zip([*built['masks'],built['constant'],built['context'],built['helper_masks']],
                        [*masks,constant,context,helper])),
                helpers=int(np.count_nonzero(sim.read_across_shots([km.q(i) for i in range(865,890)]))),
                phase=int(np.count_nonzero(sim.read_phase_flipped_across_shots()^phase)))
            assert not any(errors.values()),(target_count,label,seed,errors)
            checks.append(dict(owner=label,seed=seed,errors=errors))
        held_values=[]
        for event in new['source_norm_epochs']:
            sim=simulate(new,event['circuit'])
            actual=sim.read_across_shots(event['norm']);held=sim.read_across_shots(event['held'])
            norms=[];products=[];a,c,_=new['events'][0]['held_term']
            for value,_ in cases:
                left,right=value&4095,value>>12
                norms.append(mul(left,left)^mul(left,right)^mul(2048,mul(right,right)))
                products.append(((a&left).bit_count()&1)*((c&right).bit_count()&1))
            want=np.asarray([[bool(v>>k&1) for v in norms] for k in range(12)],dtype=bool)
            assert np.array_equal(actual,want) and np.array_equal(held[0],np.asarray(products,dtype=bool))
            held_values.append(held)
            retained.append(dict(stage=event['stage'],seed=seed,norm_values=norms,held_values=products,
                actual_norm_ids=[q.id for q in event['norm']],actual_held_ids=[q.id for q in event['held']]))
        assert np.array_equal(*held_values)
    for label,built,is_new in [('old',old,False),('new',new,True)]:
        one,two=io.BytesIO(),io.BytesIO();built['circuit'].to_file(one,format='kmb')
        build(env,target_count,is_new)['circuit'].to_file(two,format='kmb')
        assert one.getvalue()==two.getvalue()
        path=HERE/(Path(__file__).stem+f'_{target_count}_{label}.kmb');assert not path.exists();path.write_bytes(one.getvalue())
        native_receipts.append(dict(owner=label,T=built['T'],Q=890,native_path=str(path.relative_to(ROOT)),
            native_sha256=sha(path),native_bytes=len(one.getvalue()),byte_rebuilt=True))
    return dict(target_count=target_count,cases=cases,callers=[0,1],HMR_seeds=list(HMRS),
        checks=checks,actual_retained_product=retained,natives=native_receipts,
        raw_static_saving_T=1,unchanged_registered_resident_Q=865,actual_opaque_25helper_caller=True)


def retain(env,native_receipt):
    supplied=ROOT/'submitted_runtime/pkg/dqi/retain_pass.py';assert sha(supplied)==RETAIN_SHA
    path=ROOT/native_receipt['native_path'];source=path.with_suffix('.input.kmx');target=path.with_suffix('.retained.kmx')
    report_path=path.with_suffix('.retention.json')
    assert not source.exists() and not target.exists() and not report_path.exists()
    body=env.km.Circuit.from_file(str(path),format='kmb');body.to_file(str(source),format='kmx')
    result=subprocess.run([sys.executable,'-B',str(supplied),str(source),str(target),str(report_path)],
        check=True,text=True,capture_output=True)
    detail=json.loads(report_path.read_text());after=env.km.Circuit.from_file(str(target),format='kmx')
    actual=after.operation_statistics().num_toffoli_like-25
    assert after.num_qubits==890 and detail['register_qubits']==865
    assert native_receipt['T']-actual==detail['toffolis_saved_per_shot']
    row=dict(owner=native_receipt['owner'],raw_T=native_receipt['T'],retained_T=actual,Q=890,
        retention_saved_T=detail['toffolis_saved_per_shot'],held_products=detail['held_products'],
        input_kmx_sha256=sha(source),retained_kmx_sha256=sha(target),detail_sha256=sha(report_path),
        pass_output=result.stdout.strip())
    source.unlink();target.unlink();return row


def main():
    start=time.monotonic();out=Path(__file__).with_suffix('.json');assert not out.exists()
    assert sha(Affine.__file__)==AFFINE_SHA
    Affine.verify_pins();env=Affine.Bank.configure()
    components=[]
    for target_count in (2,4):
        item=native(env,target_count)
        item['retention']=[retain(env,row) for row in item['natives']]
        item['retained_net_saving_T']=item['retention'][0]['retained_T']-item['retention'][1]['retained_T']
        components.append(item)
    Affine.Bank.verify_installed(env)
    report=dict(notice=NOTICE,status='PASS_SUBMITTED_AFFINE_ONE_PRODUCT_VALUE_PHASE_AND_RETENTION_SCREEN',
        source_sha256=sha(__file__),frozen_affine_builder_sha256=AFFINE_SHA,
        frozen_owner_AST_sha256=Affine.OWNER_AST,supplied_retention_sha256=RETAIN_SHA,
        classification='MEASURED_CHANGED_REGION_NATIVE_AND_UNCHANGED_RETENTION_PASS',components=components,
        algebra='The chosen literal rank-one product of the actual preserved source halves is computed once in the first norm, reused in the identical second norm, and HMR-erased against its actual source parities. Both norms retain the complete other41 tensor terms and exact linear square terms.',
        whole_raw_model_cut_T=15,whole_finished_cut_T=None,
        actual_scope='865 resident; original affine source and targets/masks are preserved, including sourcezero. One extra helper increases this component889 to890; the frozen whole parent already peaks890.',
        no_width_owner_installed=True,no_whole_native_or_mean_claim=True,
        frozen_affine120_builder_unchanged=True,seconds=time.monotonic()-start)
    out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],source_sha256=report['source_sha256'],
        components=[dict(target_count=x['target_count'],raw_cut=x['raw_static_saving_T'],
            retained_net_cut=x['retained_net_saving_T'],retention=x['retention']) for x in components],
        seconds=report['seconds'])),flush=True)


if __name__=='__main__':main()
