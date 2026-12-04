# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Root GF24 exponent oracle and installed-D42 reciprocal packet audit."""
from pathlib import Path
import hashlib,io,json,random,sys,time
import field_oracle as F
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'agents/width_integration'))
import submitted_reciprocal_packet_proof as A
NOTICE=Path(__file__).read_text().splitlines()[0][2:]
PROOF_SHA='1ba5be52ce3495ec768aca22414d8e6e20995395ae36f2d167de2d041abbed63'


def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def multiply(a,b):
    x,y,u,v=a&4095,a>>12,b&4095,b>>12
    return (F.mul(x,u)^F.mul(2048,F.mul(y,v))) | ((F.mul(x,v)^F.mul(y,u)^F.mul(y,v))<<12)


def reciprocal(a):
    if not a:return 0
    x,e,value=a,(1<<24)-2,1
    while e:
        if e&1:value=multiply(value,x)
        x=multiply(x,x);e>>=1
    assert multiply(a,value)==1
    return value


def main():
    start=time.monotonic();out=Path(__file__).with_suffix('.json');assert not out.exists()
    proof_path=Path(A.__file__).with_suffix('.json');assert sha(proof_path)==PROOF_SHA
    owner=json.loads(proof_path.read_text());assert sha(A.__file__)==owner['source_sha256']
    assert sha(A.Adapter.__file__)==owner['adapter_sha256']
    env=A.setup();key,packet,changed,Counter,np=env;km=key.km
    controllers=(key.Controller.inverse_with_zero,key.Padding.closing,key.P.Base.Synthesis.Arithmetic.emit_closing)
    assert all(fn.__module__=='subfield64_norm_upgrade' for fn in controllers)
    checks=[];counts=[];rng=random.Random(20261116094011)
    for component in owner['components']:
        late,first,following=component['late'],component['first'],component['following']
        built=A.build(env,late,first,following);prefix=A.build(env,late,first,following,prefix_only=True)
        rows=component['cases'];n=len(rows)
        before=np.asarray([[bool(rng.getrandbits(1)) for _ in rows] for _ in range(865)],dtype=bool)
        middle=before.copy();masks=np.asarray([[bool(rng.getrandbits(1)) for _ in rows] for _ in range(865)],dtype=bool)
        for case,row in enumerate(rows):
            values=row['original'];source,denominator,second=values[:3]
            zero=int(late and source==0);unit=source^(denominator if zero else 0);assert unit
            rho=reciprocal(unit);head=multiply(denominator,rho)
            z=reciprocal(multiply(second,multiply(rho,rho))^(head>>12))
            expected=[rho,head^zero,z,*values[3:]]
            for j in range(following):expected[3+j]=multiply(values[3+j],rho if j==0 else multiply(rho,rho))
            assert expected==row['expected_cut']
            for j,(v,w) in enumerate(zip(values,expected)):
                before[24*j:24*(j+1),case]=[bool(v>>k&1) for k in range(24)]
                middle[24*j:24*(j+1),case]=[bool(w>>k&1) for k in range(24)]
            before[-1,case]=bool(row['previous']) if late else bool(case&1)
            middle[-1,case]=bool((source==0)^(z==0)) if late else before[-1,case]
        phase=((middle&masks).sum(axis=0)&1).astype(bool)
        for seed in (20261116094021,20261116094022):
            sim=km.Simulator(batch_size=n,seed=seed);sim.use_same_registers_as(prefix['circuit'])
            sim.write_across_shots(prefix['source'],before);sim.write_across_shots(prefix['probe'],masks);sim.do(prefix['circuit'])
            assert np.array_equal(sim.read_across_shots(prefix['cut']),middle)
            sim=km.Simulator(batch_size=n,seed=seed);sim.use_same_registers_as(built['circuit'])
            sim.write_across_shots(built['source'],before);sim.write_across_shots(built['probe'],masks);sim.do(built['circuit'])
            private=[km.q(j) for j in range(built['circuit'].num_qubits) if km.q(j) not in set(built['restore'])]
            errors=dict(values=int(np.count_nonzero(sim.read_across_shots(built['restore'])^before)),
                masks=int(np.count_nonzero(sim.read_across_shots(built['probe'])^masks)),
                helpers=int(np.count_nonzero(sim.read_across_shots(private))),
                phase=int(np.count_nonzero(sim.read_phase_flipped_across_shots()^phase)))
            assert not any(errors.values()),(late,first,following,seed,errors)
            checks.append(dict(late=late,first=first,following=following,seed=seed,cases=n,errors=errors))
        stream=io.BytesIO();built['circuit'].to_file(stream,format='kmb')
        assert hashlib.sha256(stream.getvalue()).hexdigest()==component['native_sha256']
        T=built['circuit'].operation_statistics().num_toffoli_like
        assert T==component['T'] and built['circuit'].num_qubits==component['Q']==889
        counts.append(dict(late=late,first=first,following=following,T=T,Q=889,
                           native_sha256=component['native_sha256'],byte_reproduced=True))
    assert controllers==(key.Controller.inverse_with_zero,key.Padding.closing,key.P.Base.Synthesis.Arithmetic.emit_closing)
    census=json.loads((ROOT/'agents/width_integration/submitted_reciprocal_packet_census.json').read_text())
    report=dict(notice=NOTICE,status='PASS_ROOT_SUBMITTED_RECIPROCAL_PACKETS_EXACT_D42_BINDING',
        source_sha256=sha(__file__),proof_source_sha256=sha(A.__file__),proof_receipt_sha256=PROOF_SHA,
        adapter_sha256=sha(A.Adapter.__file__),independent_GF24_oracle='binary polynomial base field and24-bit extension exponentiation',
        component_counts=counts,checks=checks,all865_data_and_phase_masks_preserved=True,
        D42_controller_padding_arithmetic_owners_unchanged=True,
        actual_local_tariffs=[r['T'] for r in counts],
        full_census_receipt_sha256=sha(ROOT/'agents/width_integration/submitted_reciprocal_packet_census.json'),
        whole_raw_candidate_pending_independent_native_header=True,whole_decoder_qualified=False,
        seconds=time.monotonic()-start)
    out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],local_T=report['actual_local_tariffs'],seconds=report['seconds'])),flush=True)


if __name__=='__main__':main()
