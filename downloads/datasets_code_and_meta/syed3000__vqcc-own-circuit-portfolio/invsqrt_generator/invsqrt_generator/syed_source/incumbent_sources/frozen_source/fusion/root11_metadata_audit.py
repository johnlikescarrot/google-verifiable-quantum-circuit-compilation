# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Check inherited owner-retirement identities on root11 coefficient tables."""
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np
import precision_sensitivity as ps
from root11_coefficient import coefficient_lookup11


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    variant,_,oracle=ps.ra.load_everything();base=variant.install()['lifecycle'].baseline;model=oracle._model.MODEL
    v=np.arange(2048,dtype=np.int64);address=v>>4;A=np.asarray(model['A'],np.int64)[address];S=np.asarray(model['S'],np.int64)[address]
    def bit(values,index):return (values>>index)&1
    def evaluate(plan,values):
        packed=sum(value<<i for i,value in enumerate(values))
        return np.asarray([plan.evaluate_bits(int(row)) for row in packed],np.int64)
    S0=bit(v,7)^bit(v,6)^(bit(v,5)&(bit(v,9)^bit(v,6)))
    assert np.array_equal(S0,S&1)
    first=evaluate(base.H3_INITIAL,[bit(A,i) for i in (10,11,12)]+[bit(S,3),bit(v,9),bit(v,10)])
    assert np.array_equal(first,bit(S,4))
    tables={'bounded_old_AS':coefficient_lookup11(model['A'],model['S']),
        'single_old_AS':A+(S*(15-2*(v&15))+8)//16,
        'nearest_C':np.rint(float(1<<37)/(2*v+4097).astype(float)**2).astype(np.int64)}
    rows=[]
    for name,C in tables.items():
        c9,c10,c11,c12=(bit(C,i) for i in (9,10,11,12));h0,h1,h2,h3,h4=(bit(S,i) for i in range(1,6))
        pred_h3=evaluate(base.H3_CURRENT,[c9,c10,c11,c12,h2,bit(v,9)])
        pred_h4=evaluate(base.H4_PLAN,[c11,c12,h3])
        pred_a6=c10^c11^c12^((c10^bit(v,9))&(c11^bit(v,9)))
        pred_h2=c10^c11^c12^((c9^c11)&(c9^h1))^((c9^c10^c11^h1)&(c10^h0)&(c9^c10^c11^c12^h0^h1))
        results={}
        for label,predicted,actual in [('H3_current',pred_h3,h3),('H4_current',pred_h4,h4),('A6_current',pred_a6,bit(v,10)),('H2_inverse_product',pred_h2,h2)]:
            bad=np.flatnonzero(predicted!=actual)
            results[label]=dict(mismatching_roots=len(bad),first_bad_root=int(bad[0]) if len(bad) else None)
        rows.append(dict(table=name,root_states=2048,coefficient_sha256=hashlib.sha256(C.astype('<i8').tobytes()).hexdigest(),identities=results))
    report=dict(status='EXACT_ROOT11_INTEGER_METADATA_IDENTITY_AUDIT_NOT_NATIVE_PROOF',
        implicit_S0_frame_matches=True,initial_H3_identity_matches=True,rows=rows,official_salt_panels_run=0)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
