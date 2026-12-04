# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Care-table screen of decoder invariance under erasure plus an optional parity recoding."""
from pathlib import Path
import json
import numpy as np
HERE=Path(__file__).resolve().parent

def evaluate(form,values):
    vals=[values[n] for n in form['inputs']]
    for g in form['gates']:
        L=np.bitwise_xor.reduce([vals[j] for j in g['left']]);R=np.bitwise_xor.reduce([vals[j] for j in g['right']]);vals.append(L&R)
    o=form['outputs'][0];return np.bitwise_xor.reduce([vals[i] for i in o['terms']])^o['constant']

def main():
    cases=[]
    for role,name in [('a0','form_b6_a0_k3_h2_s1'),('f8','form_b6_f8_k3_h2_s0'),('v9','form_b6_v9_k2_h1_s1')]:
        tab=json.loads((HERE/'runtime/runs/v9end'/f'tt_b6_{role}.json').read_text());form=json.loads((HERE/'runtime/runs/v9end'/f'{name}.json').read_text());r=np.array(tab['rows'],dtype=np.uint8)
        vals={name:r[:,i] for i,name in enumerate(tab['inputs'])};assert np.array_equal(evaluate(form,vals),r[:,-1]);cases.append((role,form,vals,r[:,-1]))
    plan=json.loads((HERE/'search/t17_tail_plan.json').read_text());ow=plan['exit_owners'];outputs=ow['A']+ow['H'];records=[]
    for target in outputs:
        for partner in [None]+[w for w in outputs if w!=target]:
            errors={}
            for role,form,values,truth in cases:
                v=dict(values);original=v[target];v[target]=np.zeros(len(truth),dtype=np.uint8)
                if partner:v[partner]=v[partner]^original
                errors[role]=int(np.sum(evaluate(form,v)!=truth))
            records.append({'target':target,'partner':partner,'errors':errors,'total':sum(errors.values())})
    records.sort(key=lambda r:r['total']);(HERE/'search/decoder_retirement_scan.json').write_text(json.dumps({'status':'CARE_TABLE_SCREEN_ONLY','records':records},indent=2)+'\n');print(records[:15],flush=True)
if __name__=='__main__':main()
