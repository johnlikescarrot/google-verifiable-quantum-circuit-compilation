# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Extend the exact submitted retained-child phase audit to four packet RHS targets.

This changes only the affine quotient-phase owner, not D42's closing or any
delivered candidate. It is a bounded component audit, not a whole-build cut.
"""
from pathlib import Path
from types import SimpleNamespace
import ast, hashlib, io, json, random, sys, time
import field_oracle as F
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'agents/width_integration'))
import submitted_d56_packet_builder as D56
NOTICE=Path(__file__).read_text().splitlines()[0][2:]
OWNER=ROOT/'agents/poles_gaps_collisions/nonsplit_retained_affine_norm.py'
OWNER_SHA='46be7cd76c31049bc38c329f61f81c589e629e934226bd20673feb79cf22cd43'


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def extension_mul(a,b):
    x,y,u,v=a&4095,a>>12,b&4095,b>>12
    return (F.mul(x,u)^F.mul(2048,F.mul(y,v)))|((F.mul(x,v)^F.mul(y,u)^F.mul(y,v))<<12)


def extension_inverse(a):
    if not a:
        return 0
    value,x,n=1,a,(1<<24)-2
    while n:
        if n&1:
            value=extension_mul(value,x)
        x=extension_mul(x,x)
        n>>=1
    assert extension_mul(a,value)==1
    return value


def retarget(env):
    assert sha(OWNER)==OWNER_SHA
    A=env.key.P.Seam.Div.A
    assert Path(A.__file__).resolve().is_relative_to(ROOT/'submitted_runtime')
    import tower_inverse as Tower
    from quantum_reciprocal import xor_linear
    from scalar_inverse_phase import phase_inverse_six
    namespace=dict(A=A,ORIGINAL=A.phase_affine_quotient,
        Packet=SimpleNamespace(CountingBuilder=env.Count),xor_linear=xor_linear,
        phase_inverse_six=phase_inverse_six)
    for name in ('quadratic_basis','apply_inplace_linear','init_norm','erase_norm','xor_product','phase_product','kernel'):
        namespace[name]=getattr(Tower,name)
    node=next(node for node in ast.parse(OWNER.read_text()).body if isinstance(node,ast.FunctionDef) and node.name=='make_owner')
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(OWNER),'exec'),namespace)
    return A,namespace['make_owner'],hashlib.sha256(ast.dump(node,include_attributes=False).encode()).hexdigest()


def build(env,A,make,count,old=False):
    b=env.km.CircuitBuilder()
    b.set_max_qubits(890)
    data=b.create_quantum_register(866,'submitted_affine_child_actual_context')
    source=data[:24]
    assert count == 4
    targets=[data[24*(i+1):24*(i+2)] for i in range(count)]
    masks=[b.create_classical_register(24,f'submitted_affine_child_target_mask_{i}') for i in range(count)]
    constant=b.create_classical_register(24,'submitted_affine_child_constant_mask')
    context=b.create_classical_register(866,'submitted_affine_child_context_phase')
    events=[]
    fn=A.phase_affine_quotient if old else make(events,capture=True)
    fn(b,source,tuple(zip(targets,masks)),constant)
    b.cz(context,data)
    assert b.num_allocated_qubits==866
    return dict(circuit=b.finish_circuit(),data=data,masks=masks,constant=constant,context=context,events=events)


def main():
    out=Path(__file__).with_suffix('.json')
    assert not out.exists()
    began=time.monotonic()
    env=D56.configure()
    A,make,ast_sha=retarget(env)
    preserved=(env.key.P.Base.Synthesis.Arithmetic.emit_closing,env.key.Controller.inverse_with_zero,env.key.Padding.closing)
    assert [fn.__module__ for fn in preserved]==['subfield64_norm_upgrade','subfield64_norm_upgrade','design56_key_padding_window_upgrade']
    km,np=env.km,__import__('numpy')
    cases=[0,1,2,4095,4096,16777215,2117|(1391<<12),3241|(301<<12)]
    rng=random.Random(20261116141401)
    receipts=[]
    for count in (4,):
        prior=build(env,A,make,count,old=True)
        built=build(env,A,make,count)
        before=np.asarray([[bool(rng.getrandbits(1)) for _ in cases] for _ in range(866)],dtype=bool)
        for j,value in enumerate(cases):
            before[:24,j]=[bool(value>>k&1) for k in range(24)]
        masks=[np.asarray([[bool(rng.getrandbits(1)) for _ in cases] for _ in range(24)],dtype=bool) for _ in range(count)]
        cm=np.asarray([[bool(rng.getrandbits(1)) for _ in cases] for _ in range(24)],dtype=bool)
        context=np.asarray([[bool(rng.getrandbits(1)) for _ in cases] for _ in range(866)],dtype=bool)
        phase=np.logical_xor.reduce(before&context,axis=0)
        norms=[]
        for j,value in enumerate(cases):
            inv=extension_inverse(value)
            phase[j]^=bool(sum(bool(inv>>k&1) and cm[k,j] for k in range(24))&1)
            for i in range(count):
                target=sum(int(before[24*(i+1)+k,j])<<k for k in range(24))
                quotient=extension_mul(target,inv)
                phase[j]^=bool(sum(bool(quotient>>k&1) and masks[i][k,j] for k in range(24))&1)
            a,c=value&4095,value>>12
            norms.append(F.mul(a,a)^F.mul(a,c)^F.mul(2048,F.mul(c,c)))
        checks=[]
        for seed in (20261116141411,20261116141412):
            for label,body in (('prior',prior),('retained_child',built)):
                sim=km.Simulator(batch_size=len(cases),seed=seed)
                sim.use_same_registers_as(body['circuit'])
                sim.write_across_shots(body['data'],before)
                for reg,mask in zip(body['masks'],masks):
                    sim.write_across_shots(reg,mask)
                sim.write_across_shots(body['constant'],cm)
                sim.write_across_shots(body['context'],context)
                sim.do(body['circuit'])
                errors=dict(values=int(np.count_nonzero(sim.read_across_shots(body['data'])^before)),
                    masks=sum(int(np.count_nonzero(sim.read_across_shots(reg)^data)) for reg,data in zip([*body['masks'],body['constant'],body['context']],[*masks,cm,context])),
                    helpers=int(np.count_nonzero(sim.read_across_shots([km.q(q) for q in range(866,body['circuit'].num_qubits)]))),
                    phase=int(np.count_nonzero(sim.read_phase_flipped_across_shots()^phase)))
                assert not any(errors.values()),(count,label,seed,errors)
                checks.append(dict(seed=seed,owner=label,errors=errors))
            retained=[]
            for event in built['events'][0]['observations']:
                sim=km.Simulator(batch_size=len(cases),seed=seed)
                sim.use_same_registers_as(event['circuit'])
                sim.write_across_shots(built['data'],before)
                for reg,mask in zip(built['masks'],masks):
                    sim.write_across_shots(reg,mask)
                sim.write_across_shots(built['constant'],cm)
                sim.do(event['circuit'])
                values=sim.read_across_shots(event['norm'])
                actual=[sum(int(values[k,j])<<k for k in range(12)) for j in range(len(cases))]
                want=[F.inverse(v) if v else 0 for v in norms] if event['stage']=='retained_inverse' else norms
                assert actual==want
                retained.append(sim.read_across_shots(event['inverse_child']))
            assert len(retained)==2 and np.array_equal(*retained), 'Child value changed before its real phase payment.'
        oldT=prior['circuit'].operation_statistics().num_toffoli_like
        newT=built['circuit'].operation_statistics().num_toffoli_like
        assert oldT-newT==8 and prior['circuit'].num_qubits==built['circuit'].num_qubits==890
        native=Path(__file__).with_name('submitted_affine_child_norm_targets'+str(count)+'.kmb')
        assert not native.exists()
        built['circuit'].to_file(str(native),format='kmb')
        repeat=build(env,A,make,count)
        buffer=io.BytesIO();repeat['circuit'].to_file(buffer,format='kmb')
        assert hashlib.sha256(buffer.getvalue()).hexdigest()==sha(native)
        receipts.append(dict(target_count=count,prior_T=oldT,new_T=newT,cut_T=8,Q=890,
            native_sha256=sha(native),native_bytes=native.stat().st_size,byte_rebuilt=True,
            checks=checks,original_norm_and_retained_child_checked_at_phase_payment=True))
    assert preserved==(env.key.P.Base.Synthesis.Arithmetic.emit_closing,env.key.Controller.inverse_with_zero,env.key.Padding.closing)
    report=dict(notice=NOTICE,status='PASS_ROOT_SUBMITTED_D56_FOUR_TARGET_RETAINED_GF64_AFFINE_PHASE_COMPONENT',
        source_sha256=sha(__file__),literal_owner_source_sha256=OWNER_SHA,literal_function_AST_sha256=ast_sha,
        actual_submitted_arithmetic_source_sha256=sha(A.__file__),root_independent_oracle='GF24 binary-extension exponentiation over independently coded GF4096',
        cases=cases,components=receipts,D42_and_D56_owners_unchanged=True,
        classification='MEASURED_OFFICIAL_ENGINE_CHANGED_REGION; WHOLE_CALL_COUNT_AND_FINISHING_PENDING',
        current_bank_modified=False,whole_cut_credited_T=0,seconds=time.monotonic()-began)
    out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],components=[{k:r[k] for k in ('target_count','prior_T','new_T','Q')} for r in receipts],seconds=report['seconds'])),flush=True)


if __name__=='__main__':
    main()
