# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Two GF16 shared sites via polynomial-generator shift and scalar orbits."""
from pathlib import Path
import json,itertools,random,time,hashlib
import reopen_correlated186 as T
U=T.U;B=T.B;E=T.E;K=B.K;mul=U.mul;emb=U.emb
TARGETS=[6,18,20,72,78,90,92,258,260,272,278,330,332,344,350,1056,1062,1074,1076,1128,1134,1146,1148,1314,1316,1328,1334,1386,1388,1400,1406]

def norm(x):return mul(x,U.conjugate(x))

def search(targets=TARGETS):
    desired={K.mul(1^K.invert(q),1^K.invert(q)):q for q in targets}
    seen={};shifts=[];subfield=[emb(i) for i in range(16)]
    for shift in range(4096):
        if shift!=min(shift^a for a in subfield):continue
        generator=4096^shift
        if E.pw(generator,256,mul)==generator:continue
        shifts.append(shift)
        for r in range(16):
            x=generator^emb(r)
            for t in range(1,16):
                y=x^emb(t)
                for c in range(1,16):
                    C=emb(c);den=mul(x,y^1)^mul(C,mul(y,x^1))
                    if not den:continue
                    v=U.conjugate(mul(mul(mul(x^mul(C,y),x^1),y^1),U.inverse(den)))
                    if not v:continue
                    N=norm(1^U.inverse(v))
                    if N in desired and desired[N] not in seen:
                        seen[desired[N]]=dict(v=v,r=r,s=r^t,shift=shift)
        print(json.dumps(dict(generator_shift=shift,covered=len(seen),targets=len(targets))),flush=True)
        if len(seen)==len(targets):break
    return seen,shifts

def build(q,choice):
    base,params,_=T.build(**choice)
    A=1^K.invert(q);newA=1^U.inverse(choice['v'])
    assert norm(A)==norm(newA)
    ratio=mul(newA,U.inverse(A))
    eta=1 if ratio==1 else 1^U.conjugate(ratio)
    assert eta and mul(U.conjugate(eta),U.inverse(eta))==ratio
    ieta=U.inverse(eta);correction=mul(mul(eta,eta),U.inverse(U.conjugate(eta)))
    hr=E.colsrows([mul(eta,1<<i) for i in range(24)],24)
    dr=E.colsrows([mul(ieta,1<<i) for i in range(24)],24)
    terms=[(E.compose(a,hr),E.compose(b,dr),(w&((1<<24)-1))|(mul(correction,w>>24)<<24)) for a,b,w in base]
    return terms,dict(q=q,eta=eta,output_correction=correction,**params)

def main():
    started=time.monotonic();choices,shifts=search();assert len(choices)==len(TARGETS)
    cases=[];saved=None
    for q in TARGETS:
        terms,params=build(q,choices[q]);iq=K.invert(q)
        L=lambda H:mul(iq,H)^(H>>12)
        for i,j in itertools.product(range(24),repeat=2):
            H,D=1<<i,1<<j
            assert E.value(terms,H,D)==mul(H,D)|(mul(L(H),mul(D,D))<<24)
        rng=random.Random(202611131860+q)
        for _ in range(256):
            H,D=rng.randrange(1<<24),rng.randrange(1<<24)
            assert E.value(terms,H,D)==mul(H,D)|(mul(L(H),mul(D,D))<<24)
        cases.append(dict(**params,basis_checks=576,random_checks=256))
        if saved is None:saved=terms
    report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],classification='EXACT186_ALL_CURRENT_REPEATED_PLACE_DIFFERENCES',output='low24=H*D;high24=(H/q+H_hi)*D^2',rank=186,target_differences=TARGETS,generator_shifts_searched=shifts,choices=choices,cases=cases,terms=saved,tensor_sha256=hashlib.sha256(json.dumps(saved,separators=(',',':')).encode()).hexdigest(),paired_rank_with173=359,second_query_saving_vs192=1632,gross_paired_saving_vs396=10064,group_pairs=272,seconds=time.monotonic()-started,limitations=['Terms store first q=6; build(q,choices[q]) emits each public-q specialization.','No full decoder or controller/failure-law claim.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('terms','cases','choices')},indent=2))

if __name__=='__main__':main()
