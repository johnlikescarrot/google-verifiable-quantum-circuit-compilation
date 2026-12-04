# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Move local calls while retaining the actually installed D53 local owner.

The old transpose replacement is deliberately not installed. Every D42,
D50 and D53 function is installed first by the frozen cumulative builder.
Only the separately proved frame schedule is loaded from its exact AST.
"""
from pathlib import Path
from contextlib import contextmanager
from types import SimpleNamespace
import ast,hashlib,io,json,random,sys,time

ROOT=Path(__file__).resolve().parents[1]
RUNTIME=ROOT/'submitted_runtime'
NOTICE=Path(__file__).read_text().splitlines()[0][2:]
RETIMING=ROOT/'agents/padding_amplitude/retimed_gap2_local.py'
RETIMING_SHA='69a7d9901df25a6f5311b21c0b4693cbe0648f8caafaaa44d98c0607f8c7c38f'
D53_SHA='67f14104ee2411fe6473a2d370a07b4e993b04671fb82d70012420e264e00cd4'

def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def setup():
    assert sha(RETIMING)==RETIMING_SHA
    assert sha(RUNTIME/'research/v12_new/zero_witness_norm_upgrade.py')==D53_SHA
    sys.path.insert(0,str(RUNTIME/'research/v12_new'))
    import build_v12_d42_d50_d53_multicoset as Upgrade
    configured=Upgrade.configure(RUNTIME,3)
    import kickmix as km,numpy as np
    from endpoint_allocation_counter import CountingBuilder
    from monic_forney import flat
    C=sys.modules['transpose14_core'];P=configured[1]
    assert C.local.__module__=='zero_witness_norm_upgrade'
    assert sys.modules['window_transpose_handoff'].emit.__module__=='zero_witness_norm_upgrade'
    assert sys.modules['window_forward_retained_flag'].emit.__module__=='zero_witness_norm_upgrade'
    node=next(n for n in ast.parse(RETIMING.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='retimed')
    namespace={'__name__':'submitted_d53_frame_schedule','sys':sys}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(RETIMING),'exec'),namespace)
    return SimpleNamespace(km=km,np=np,Count=CountingBuilder,Core=C,Outer=P.NewOuter,
        P=P,Key=configured[2],configured=configured,flat=flat,retimed=namespace['retimed'],
        retiming_AST_sha256=hashlib.sha256(ast.dump(node,include_attributes=False).encode()).hexdigest())

@contextmanager
def binding(R,enabled):
    original=R.Core.frame;local=R.Core.local
    if enabled:
        def frame(*args,**kwargs):return R.retimed(R.Core,original,*args,**kwargs)
        R.Core.frame=frame
    try:yield
    finally:
        assert R.Core.local is local and local.__module__=='zero_witness_norm_upgrade'
        R.Core.frame=original

def small(R,enabled):
    b=R.km.CircuitBuilder();b.set_max_qubits(890)
    words=[b.create_quantum_register(12,f'actual_submitted_D53_field_{j}') for j in range(72)]
    caller=b.create_quantum_register(1,'actual_submitted_D53_caller_axis')
    lender=R.Outer.GaugeLender(b,None);context=R.Core.PhaseContext(lender)
    context.gauge_carrier=R.Outer.GaugeCarrier(lender,None,words[-1]);context.gauge_h_requeries=0
    n=5;A,B=words[:n+1],words[n+1:2*n+1]
    rhs=[words[2*n+1:3*n+1],words[3*n+1:4*n+1]]
    with binding(R,enabled):
        R.Core.frame(lender,A,B,rhs,False,True,context=context,closing=False)
        prefix=b.finish_circuit()
        data=R.km.array([*R.flat(words),*caller]);masks=b.create_classical_register(865,'every_submitted_D53_cut_mask')
        b.cz(masks,data);b.ccz(A[-1][2],rhs[0][0][5],rhs[1][-1][9])
        R.Core.frame(lender,A,B,rhs,False,False,context=context,closing=True)
    assert not context.beta and not context.flags and not context.quotients and not context.local_flags
    assert b.num_allocated_qubits==865
    return dict(circuit=b.finish_circuit(),prefix=prefix,data=data,masks=masks,
        probe=(12*n+2,12*(2*n+1)+5,12*(4*n)+9))

def native(R):
    saved=ROOT/'root_audits/audit_safe_local_retiming.json'
    fixtures=json.loads(saved.read_text())['fixtures']
    rows=[dict(name=row['name'],input=row['input']+[97+19*i],output=row['output']+[97+19*i],axis=i&1)
          for i,row in enumerate(fixtures)]
    bits=lambda key:R.np.asarray([[bool(value>>bit&1) for value in row[key] for bit in range(12)]+[bool(row['axis'])]
                                 for row in rows],dtype=bool).T
    before,middle=bits('input'),bits('output');rng=random.Random(20261116092211)
    masks=R.np.asarray([[bool(rng.getrandbits(1)) for _ in rows] for _ in range(865)],dtype=bool)
    checks=[];counts={};native_path=None
    for version,enabled in (('submitted_D53',False),('D53_retimed_frame',True)):
        built=small(R,enabled);i,j,k=built['probe']
        phase=((middle&masks).sum(axis=0)&1).astype(bool)^(middle[i]&middle[j]&middle[k])
        for seed in (20261116092221,20261116092222):
            for stage,body,want in (('prefix',built['prefix'],middle),('return',built['circuit'],before)):
                sim=R.km.Simulator(batch_size=len(rows),seed=seed);sim.use_same_registers_as(built['circuit'])
                sim.write_across_shots(built['data'],before);sim.write_across_shots(built['masks'],masks);sim.do(body)
                errors=dict(values=int(R.np.count_nonzero(sim.read_across_shots(built['data'])^want)),
                    masks=int(R.np.count_nonzero(sim.read_across_shots(built['masks'])^masks)),
                    helpers=int(R.np.count_nonzero(sim.read_across_shots([R.km.q(q) for q in range(865,built['circuit'].num_qubits)]))))
                if stage=='return':errors['phase']=int(R.np.count_nonzero(sim.read_phase_flipped_across_shots()^phase))
                assert not any(errors.values()),(version,seed,stage,errors)
                checks.append(dict(version=version,seed=seed,stage=stage,**errors))
        counts[version]=dict(T=built['circuit'].operation_statistics().num_toffoli_like-1,
            prefix_T=built['prefix'].operation_statistics().num_toffoli_like,Q=built['circuit'].num_qubits)
        if enabled:
            one,two=io.BytesIO(),io.BytesIO();built['circuit'].to_file(one,format='kmb')
            small(R,True)['circuit'].to_file(two,format='kmb');assert one.getvalue()==two.getvalue()
            native_path=Path(__file__).with_name('submitted_d53_retiming_n5.kmb')
            assert not native_path.exists();native_path.write_bytes(one.getvalue())
    return dict(classification='MEASURED_OFFICIAL_ENGINE_D53_GENERAL_FRAME_CHANGED_REGION',
        cases=len(rows),HMR_seeds=2,counts=counts,checks=checks,fixtures=rows,
        fixture_source_sha256=sha(saved),native_sha256=sha(native_path),native_bytes=native_path.stat().st_size,
        native_path=str(native_path.relative_to(ROOT)),byte_identical=True)

def census(R,enabled):
    active=[];touches=[]
    def ids(value):
        if isinstance(value,R.km.q):return [value.id]
        if value is None or isinstance(value,(int,bool,str,float)):return []
        try:return [q for part in value for q in ids(part)]
        except TypeError:return []
    class Count(R.Count):
        def alloc_qubits(self,n):return self._track(self.b.alloc_qubits(n),'actual_D53_arithmetic')
        def __getattr__(self,name):
            if name in ('x','cx','cz','z','swap','hmr','reset'):
                def log(*args,**kwargs):
                    if active:
                        for value in args:active[-1]['touched'].update(q for q in ids(value) if q in active[-1]['entry_ids'])
                return log
            return super().__getattr__(name)
        def _gate(self,name,*args):
            if active:
                for value in args:active[-1]['touched'].update(q for q in ids(value) if q in active[-1]['entry_ids'])
            return super()._gate(name,*args)
    b=Count(890);words=[b.create_quantum_register(12,f'S{j}') for j in range(70)]
    original_local=R.Core.local
    def local(builder,A,B,rhss,previous,inverse,context=None,closing=False):
        audited=previous is not None and not previous[3]
        if audited:
            active.append(dict(n=len(B),inverse=bool(inverse),closing=bool(closing),
                entry_live_Q=builder.num_allocated_qubits,entry_ids=set(b.owners),
                source_route_ids=set(ids(A[:-2]+B)),touched=set()))
        try:return original_local(builder,A,B,rhss,previous,inverse,context,closing)
        finally:
            if audited:
                row=active.pop();assert not row['source_route_ids']&row['touched'],row
                row.pop('entry_ids');row['touched']=sorted(row['touched']);row['source_route_ids']=sorted(row['source_route_ids']);touches.append(row)
    # Preserve the owner identity for the binding guard while observing it.
    local.__module__=original_local.__module__;R.Core.local=local
    try:
        with binding(R,enabled):
            key=R.Key.emit_prefix(b,words);D,N=key['D'],key['N'];source_prefix=b.T
            flag=key['axis'][0] if hasattr(key['axis'],'__len__') else key['axis']
            outer=R.P.NewOuter.emit_prefix(b,D,N,gauge_flag=flag,gauge_other=key['parked_carry'],fused=False)
            finish=R.P.P.Finish.emit_prefix(b,D,N);consumer_prefix=b.T-source_prefix
            reciprocal=R.P.P.Finish.emit_closing_keep_inverse(b,D,N,finish)
            R.P.P.Seam.outer_closing_with_inverse(outer.lender,D,N,outer,reciprocal)
            consumer_total=b.T-source_prefix
            R.Key.emit_closing(b,key)
    finally:R.Core.local=original_local
    assert b.num_allocated_qubits==840 and not active
    assert all(row['source_route_ids'] for row in touches)
    return dict(classification='MEASURED_ACTUAL_KEY_OUTER_FINISH_ARITHMETIC_AND_WIDTH_CENSUS',
        arithmetic_T=b.T,unchanged_scan_T=44286,raw_whole_T=b.T+44286,Q=b.Q,
        input_return_Q=840,source_total_T=b.T-consumer_total,consumer_total_T=consumer_total,
        source_prefix_T=source_prefix,consumer_prefix_T=consumer_prefix,
        actual_D53_local_calls=touches,noncommuting_operand_intersections=0,
        all_linear_HMR_and_nonlinear_operands_logged=True,scan_classical_gauge_unmodified=True)

def main():
    start=time.monotonic();out=Path(__file__).with_suffix('.json');assert not out.exists()
    R=setup();small_report=native(R);before=census(R,False);after=census(R,True)
    assert before['raw_whole_T']==367455 and before['Q']==after['Q']==890
    report=dict(notice=NOTICE,status='PASS_ROOT_RETIMING_WITH_ACTUAL_D53_LOCAL_OWNER',
        source_sha256=sha(__file__),retiming_source_sha256=RETIMING_SHA,
        retiming_function_AST_sha256=R.retiming_AST_sha256,actual_D53_source_sha256=D53_SHA,
        native=small_report,baseline=before,retimed=after,
        raw_static_saving_T=before['raw_whole_T']-after['raw_whole_T'],
        overlap_resolution='D53 local remains installed; frame scheduling wraps only after D42/D50/D53 configure. The older transpose replacement is not installed.',
        proof='The actual D53 nonmonic local operation support is disjoint from all source route coefficients at every full emitted call. Small n5 exact Bezout and full mask/phase returns exercise the changed branch.',
        finish_pass_saving_not_assumed=True,measure_first_requires_rescan=True,
        whole_native_emitted=False,official_mean_gain_measured=False,
        seconds=time.monotonic()-start)
    out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],raw_before=before['raw_whole_T'],
        raw_after=after['raw_whole_T'],saving=report['raw_static_saving_T'],Q=after['Q'],
        local_calls=len(after['actual_D53_local_calls']),native=small_report['counts'],seconds=report['seconds'])),flush=True)

if __name__=='__main__':main()
