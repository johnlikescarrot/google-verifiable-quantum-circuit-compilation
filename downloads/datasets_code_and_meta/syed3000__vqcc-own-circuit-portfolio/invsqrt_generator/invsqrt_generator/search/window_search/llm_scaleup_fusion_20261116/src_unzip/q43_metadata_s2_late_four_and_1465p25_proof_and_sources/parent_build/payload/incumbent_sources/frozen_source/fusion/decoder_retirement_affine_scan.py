# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Care-table screen of decoder invariance under erasure plus an optional parity recoding."""
from pathlib import Path
import json,sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'runtime/tools'))
import kmsim

def evaluate(form,values,all_values=False):
    vals=[values[n] for n in form['inputs']]
    for g in form['gates']:
        L=np.bitwise_xor.reduce([vals[j] for j in g['left']]);R=np.bitwise_xor.reduce([vals[j] for j in g['right']]);vals.append(L&R)
    if all_values:return vals
    o=form['outputs'][0];return np.bitwise_xor.reduce([vals[i] for i in o['terms']])^o['constant']

def main():
    cases=[]
    for role,name in [('a0','form_b6_a0_k3_h2_s1'),('f8','form_b6_f8_k3_h2_s0'),('v9','form_b6_v9_k2_h1_s1')]:
        tab=json.loads((HERE/'runtime/runs/v9end'/f'tt_b6_{role}.json').read_text());form=json.loads((HERE/'runtime/runs/v9end'/f'{name}.json').read_text());r=np.array(tab['rows'],dtype=np.uint8)
        vals={name:r[:,i] for i,name in enumerate(tab['inputs'])};assert np.array_equal(evaluate(form,vals),r[:,-1]);cases.append((role,form,vals,r[:,-1]))
    plan=json.loads((HERE/'search/t17_tail_plan.json').read_text());ow=plan['exit_owners'];outputs=ow['A']+ow['H'];records=[]
    for target in outputs:
        for partner in [None]+[w for w in outputs if w!=target]:
            errors={}; forms={}
            for role,form,values,truth in cases:
                v=dict(values);original=v[target];v[target]=np.zeros(len(truth),dtype=np.uint8)
                if partner:v[partner]=v[partner]^original
                errors[role]=int(np.sum(evaluate(form,v)!=truth))
                vals=evaluate(form,v,True)
                def pack(col):return int.from_bytes(np.packbits(col,bitorder='little').tobytes(),'little')
                expr=kmsim.solve_span([(1<<len(truth))-1]+[pack(col) for col in vals],pack(truth))
                if expr is not None:
                    f=dict(form);f['outputs']=[{'name':form['outputs'][0]['name'],'constant':expr&1,'terms':[i for i in range(len(vals)) if expr>>(i+1)&1]}];forms[role]=f
            records.append({'target':target,'partner':partner,'errors':errors,'total':sum(errors.values()),'affine_recovered_roles':list(forms),'forms':forms})
    records.sort(key=lambda r:(-len(r['affine_recovered_roles']),r['total']));(HERE/'search/decoder_retirement_affine_scan.json').write_text(json.dumps({'status':'CARE_TABLE_SCREEN_ONLY','records':records},indent=2)+'\n');print([{k:v for k,v in r.items() if k!='forms'} for r in records[:20]],flush=True)
if __name__=='__main__':main()
