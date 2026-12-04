# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact last endpoint normalizer/seed with direct squared first scale.

The middle map remains (u/N²,v/N³,1/N). The first target's two repeated
scales are one scale by N² in each direction; all four HMR input masks
and the two return quotient-phase groups retain explicit ownership.
"""
from pathlib import Path
import sys,json,random,io,hashlib,time
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'research/arithmetic'),str(Path(__file__).parent)]
import fused_last_normalizer_seed as Old
R,C=Old.R,Old.C
km=C.km

def prefix(builder,u,v,N):
    mN=R.inverse_replace(builder,N)
    R.power_map(builder,N,2)
    mu=R.product_replace(builder,u,N);mv=R.product_replace(builder,v,N)
    R.power_map(builder,N,2048)
    msv=R.product_replace(builder,v,N)
    return mN,mu,mv,msv

def closing(builder,u,v,N,record):
    mN,mu,mv,msv=record
    mI=R.inverse_replace(builder,N)
    R.power_map(builder,N,2);mtu=R.product_replace(builder,u,N);R.power_map(builder,N,2048)
    mtv=R.product_replace(builder,v,N)
    # u is now original; v is original/N². These return masks require
    # mtu*u/N² + mtv*v/N + mI/N, in exactly that mixed-power order.
    Old.pay_debt(builder,N,v,u,mI,mtv,mtu,second_power=2)
    for mask in (mI,mtv,mtu):builder.free(mask)
    for word,mask in ((u,mu),(v,msv),(N,mN)):builder.cz(mask,word);builder.free(mask)
    R.power_map(builder,N,2);mrv=R.product_replace(builder,v,N);R.power_map(builder,N,2048)
    zero=R.init_classical(builder)
    Old.pay_debt(builder,N,u,v,None,zero,mrv,second_power=2)
    builder.free(zero);builder.free(mrv)
    builder.cz(mv,v);builder.free(mv)

def build():
    b=km.CircuitBuilder();words=[b.create_quantum_register(12,n) for n in ('u','v','N')]
    probe=b.create_classical_register(36,'same_seed_probe');rec=prefix(b,*words)
    b.cz(probe,km.array([q for w in words for q in w]));b.ccz(words[0][0],words[1][1],words[2][2])
    closing(b,*words,rec)
    return b.finish_circuit(),words,probe

def main():
    started=time.monotonic();rng=random.Random(20261114839);F=C.B.FIELD
    circ,words,probe=build();data=[];masks=[];phases=[]
    for n in range(1,4096):
        u,v=rng.randrange(4096),rng.randrange(4096)
        if n%5==0:u=0
        if n%7==0:v=0
        inv=F.invert(n);i2=F.mul(inv,inv);out=[F.mul(u,i2),F.mul(v,F.mul(i2,inv)),inv]
        mask=[rng.randrange(4096) for _ in range(3)]
        phases.append((sum((a&m).bit_count() for a,m in zip(out,mask))^((out[0]&1)*((out[1]>>1)&1)*((out[2]>>2)&1)))&1)
        data.append([u,v,n]);masks.append(mask)
    data=C.np.array(data,dtype=C.np.int64);masks=C.np.array(masks,dtype=C.np.int64)
    for seed in (20261114839,20261114840):R.check_native(circ,words,[probe[:12],probe[12:24],probe[24:]],data,masks,phases,seed)
    T=circ.operation_statistics().num_toffoli_like-1;assert T==533,T
    assert circ.num_qubits==58,circ.num_qubits
    stream=io.BytesIO();circ.to_file(stream,format='kmb')
    out=dict(notice=Path(__file__).read_text().splitlines()[0][2:],status='PASS_NATIVE_DIRECT_SQUARE_ENDPOINT_SEED',T=T,old_T=617,saving_static_T=84,
             expected_mean_saving_T=84+62*(2**-12-2**-24),helpers=22,old_helpers=22,map='(u,v,N)->(u/N²,v/N³,1/N)',
             domain='N nonzero; arbitraryu,v includingzeros',cases=len(data),seeds=2,value_errors=0,phase_errors=0,scratch_zero=True,classical_masks_preserved=True,
             return_debts=['mI/N + mtv*(v/N²)/N + mtu*u/N²','mrv*v/N²'],
             mean_explanation='84 unconditional T removed. The second62-T quotient-phase group now has one independent12-bit mask instead of two, so its all-zero bypass probability risesfrom2^-24 to2^-12; first-groupconstantbranchunchanged.',
             sha256=hashlib.sha256(stream.getvalue()).hexdigest(),seconds=time.monotonic()-started,
             limitations=['Whole endpoint-local and key integration are separate.','No common scalar gauge changes or new exceptional exclusions.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
