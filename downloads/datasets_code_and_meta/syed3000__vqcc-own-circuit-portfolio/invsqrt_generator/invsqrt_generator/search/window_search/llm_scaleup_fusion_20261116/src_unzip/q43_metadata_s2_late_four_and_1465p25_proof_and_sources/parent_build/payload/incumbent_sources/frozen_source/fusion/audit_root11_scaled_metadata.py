# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Audit old owner-retirement predicates after scaling C and S by two."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import precision_sensitivity as ps


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--contract',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    rec=json.loads(a.contract.read_text());assert rec['coefficient_extra_bits']==1
    variant,_,_=ps.ra.load_everything();base=variant.install()['lifecycle'].baseline
    v=np.arange(2048,dtype=np.int64);address=v>>4
    A=np.asarray(rec['A'],np.int64)[address]>>1;S=np.asarray(rec['S'],np.int64)[address]>>1;C=np.asarray(rec['C'],np.int64)>>1
    def bit(z,j):return (z>>j)&1
    def ev(plan,values):
        packed=sum(z<<i for i,z in enumerate(values))
        return np.asarray([plan.evaluate_bits(int(z)) for z in packed],np.int64)
    c9,c10,c11,c12=(bit(C,j) for j in (9,10,11,12));h0,h1,h2,h3,h4=(bit(S,j) for j in range(1,6))
    pairs=[
        ('implicit_S1',bit(v,7)^bit(v,6)^(bit(v,5)&(bit(v,9)^bit(v,6))),S&1),
        ('initial_S5',ev(base.H3_INITIAL,[bit(A,j) for j in (10,11,12)]+[bit(S,3),bit(v,9),bit(v,10)]),h3),
        ('current_S5',ev(base.H3_CURRENT,[c9,c10,c11,c12,h2,bit(v,9)]),h3),
        ('current_S6',ev(base.H4_PLAN,[c11,c12,h3]),h4),
        ('root_v10',c10^c11^c12^((c10^bit(v,9))&(c11^bit(v,9))),bit(v,10)),
        ('inverse_S4',c10^c11^c12^((c9^c11)&(c9^h1))^((c9^c10^c11^h1)&(c10^h0)&(c9^c10^c11^c12^h0^h1)),h2)
    ]
    rows=[]
    for name,pred,want in pairs:
        ix=np.flatnonzero(pred!=want);rows.append(dict(name=name,mismatching_roots=len(ix),addresses=sorted(set(map(int,address[ix]))),first_roots=list(map(int,v[ix[:12]]))))
    record=dict(notice=rec.get('notice'),status='EXACT_SCALED_METADATA_OLD_IDENTITIES_AUDIT_ONLY',roots=2048,
                coefficient_contract_sha256=hashlib.sha256(a.contract.read_bytes()).hexdigest(),predicates=rows,
                extra_S0_is_constant=bool(np.all((np.asarray(rec['S'])&1)==(rec['S'][0]&1))),native_all_branch_proof=False)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record,indent=2),flush=True)


if __name__=='__main__':main()
