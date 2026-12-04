# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""First endpoint normalizer using the closed shared-cache reciprocal pair."""
from pathlib import Path
import sys,json,random,io,hashlib,time
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'research/arithmetic'),str(Path(__file__).parent)]
import reopen_endpoint_shared_norm_cache as Cache
import reciprocal_carry_normalization as Old
import fused_last_normalizer_seed as Fused
C,R=Old.C,Old
km=C.km

def prefix(builder,u,v,N):
    cached=Cache.invert_with_cache(builder,N,keep=True)
    mu=R.product_replace(builder,u,N)
    R.power_map(builder,N,2);mv=R.product_replace(builder,v,N);R.power_map(builder,N,2048)
    Cache.invert_with_cache(builder,N,cached)
    return mu,mv

def closing(builder,u,v,N,record):
    mu=R.product_replace(builder,u,N)
    R.power_map(builder,N,2);mv=R.product_replace(builder,v,N);R.power_map(builder,N,2048)
    Fused.pay_debt(builder,N,u,v,None,mu,mv,second_power=2)
    for mask in (mu,mv):builder.free(mask)
    for word,mask in zip((u,v),record):builder.cz(mask,word);builder.free(mask)

def build():
    b=km.CircuitBuilder();words=[b.create_quantum_register(12,n) for n in ('u','v','N')]
    probe=b.create_classical_register(36,'midpoint_probe');record=prefix(b,*words)
    b.cz(probe,km.array([q for w in words for q in w]));b.ccz(words[0][0],words[1][1],words[2][2])
    closing(b,*words,record)
    return b.finish_circuit(),words,probe

def main():
    started=time.monotonic();rng=random.Random(20261114835);F=C.B.FIELD
    circuit,words,probe=build();data=[];masks=[];phases=[]
    for n in range(1,4096):
        u,v=rng.randrange(4096),rng.randrange(4096)
        if n%7==0:u=0
        if n%11==0:v=0
        iv=F.invert(n);out=[F.mul(u,iv),F.mul(v,F.mul(iv,iv)),n]
        mask=[rng.randrange(4096) for _ in range(3)]
        phases.append((sum((a&m).bit_count() for a,m in zip(out,mask))^((out[0]&1)*((out[1]>>1)&1)*((out[2]>>2)&1)))&1)
        data.append([u,v,n]);masks.append(mask)
    data=C.np.array(data,dtype=C.np.int64);masks=C.np.array(masks,dtype=C.np.int64)
    for seed in (20261114835,20261114836):R.check_native(circuit,words,[probe[:12],probe[12:24],probe[24:]],data,masks,phases,seed)
    stream=io.BytesIO();circuit.to_file(stream,format='kmb')
    t=circuit.operation_statistics().num_toffoli_like-1
    assert t==344,t
    assert circuit.num_qubits==58,circuit.num_qubits
    report=dict(notice=Path(__file__).read_text().splitlines()[0][2:],status='PASS_NATIVE_ENDPOINT_FIRST_NORMALIZER_CACHE',T=t,old_T=387,static_saving_T=43,
                expected_mean_saving_T=16+4/64+27*(2**-24)*(1-2**-12),data_Q=36,helpers=22,prefix_helpers=18,old_helpers=22,
                native_cases=len(data),seeds=2,value_errors=0,phase_errors=0,scratch_zero=True,masks_preserved=True,
                map='(u,v,N)->(u/N,v/N^2,N)',domain='N unit; arbitrary u,v including zero',
                sha256=hashlib.sha256(stream.getvalue()).hexdigest(),seconds=time.monotonic()-started,
                mean_explanation='16 static T removed from the two-inversion source interval, plus4/64 from the fresh6-bit cached inverse phase zero-mask bypass. The old inverse-only 27 T branch occurs only when both independent12-bit target masks vanish; its own inverse mask is nonzero with probability1-2^-12.',
                limitations=['Whole endpoint/local and complete decoder wrapper must import this new normalizer explicitly.','No new rare-zero omission.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
