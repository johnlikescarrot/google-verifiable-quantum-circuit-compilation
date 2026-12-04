# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Bounded XOR-AND synthesis with an allowed integer output set per care row."""
from pathlib import Path
import argparse
import hashlib
import json
import time
import pycryptosat


def evaluate(form,value):
    n=len(form['inputs']);bits=[(value>>i)&1 for i in range(n)]
    def parity(terms):
        result=0
        for term in terms:result^=bits[term]
        return result
    for gate in form['gates']:bits.append(parity(gate['left'])&parity(gate['right']))
    return sum((out['constant']^parity(out['terms']))<<i for i,out in enumerate(form['outputs']))


def synthesize(n,care,allowed,k,seconds):
    solver=pycryptosat.Solver(threads=1,time_limit=seconds);count=0
    def new():
        nonlocal count
        count+=1;return count
    def product(a,b):
        c=new();solver.add_clause([-c,a]);solver.add_clause([-c,b]);solver.add_clause([c,-a,-b]);return c
    L=[[new() for _ in range(n+g)] for g in range(k)]
    R=[[new() for _ in range(n+g)] for g in range(k)]
    O=[[new() for _ in range(n+k)] for _ in range(3)];constant=[new() for _ in range(3)]
    gates=[[new() for _ in care] for _ in range(k)]
    for g in range(k):
        for i in range(n+g):
            solver.add_clause([-R[g][i]]+L[g][:i])
            solver.add_clause([-R[g][i],-L[g][i]]+R[g][:i])
        solver.add_clause(L[g]);solver.add_clause(R[g])
        for row,value in enumerate(care):
            factors=[]
            for side in (L[g],R[g]):
                terms=[side[i] for i in range(n) if value>>i&1]
                terms.extend(product(side[n+h],gates[h][row]) for h in range(g))
                factor=new();solver.add_xor_clause(terms+[factor],False);factors.append(factor)
            output=gates[g][row]
            solver.add_clause([-output,factors[0]]);solver.add_clause([-output,factors[1]])
            solver.add_clause([output,-factors[0],-factors[1]])
    for row,value in enumerate(care):
        outputs=[]
        for bit in range(3):
            terms=[O[bit][i] for i in range(n) if value>>i&1]+[constant[bit]]
            terms.extend(product(O[bit][n+h],gates[h][row]) for h in range(k))
            output=new();solver.add_xor_clause(terms+[output],False);outputs.append(output)
        for invalid in set(range(8))-set(allowed[value]):
            solver.add_clause([-outputs[i] if invalid>>i&1 else outputs[i] for i in range(3)])
    for g in range(k):
        users=[O[i][n+g] for i in range(3)]+[side[n+g] for h in range(g+1,k) for side in (L[h],R[h])]
        solver.add_clause(users)
    began=time.monotonic();sat,model=solver.solve();elapsed=time.monotonic()-began
    if sat is not True:return dict(status='UNSAT' if sat is False else 'TIMEOUT',k=k,seconds=elapsed,variables=count)
    form=dict(status='SAT',k=k,seconds=elapsed,variables=count,inputs=[f'x{i}' for i in range(n)],
        gates=[dict(left=[i for i in range(n+g) if model[L[g][i]]],right=[i for i in range(n+g) if model[R[g][i]]]) for g in range(k)],
        outputs=[dict(constant=int(bool(model[constant[t]])),terms=[i for i in range(n+k) if model[O[t][i]]]) for t in range(3)])
    table=[evaluate(form,value) for value in range(1<<n)]
    assert all(table[value] in allowed[value] for value in care)
    form['integer_output_table']=table
    last=[g for g in range(k)]
    for g,gate in enumerate(form['gates']):
        for index in gate['left']+gate['right']:
            if index>=n:last[index-n]=max(last[index-n],g)
    live=[];peak=0
    for g in range(k):
        live.append(g);peak=max(peak,len(live));live=[h for h in live if last[h]>g]
    form['optimistic_live_gate_values_with_immediate_output_accumulation']=peak
    form['physical_cleanup_width_and_gate_cost_not_proved']=True
    return form


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--constraints',type=Path,required=True)
    ap.add_argument('--case',default='all');ap.add_argument('--k',type=int,default=8)
    ap.add_argument('--seconds',type=float,default=45);ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();data=json.loads(a.constraints.read_text());case=next(c for c in data['cases'] if c['choice']==a.case)
    assert case['feasible_all_care_cells'];n=data['root_high_bits']+data['reflected_residual_high_bits']
    care=[i for i,count in enumerate(data['care_counts']) if count]
    form=synthesize(n,care,case['allowed_correction_values'],a.k,a.seconds)
    form.update(status_scope='BOOLEAN_NUMERICAL_CORRECTION_CERTIFICATE_ONLY',
        constraints_path=str(a.constraints.resolve()),constraints_sha256=hashlib.sha256(a.constraints.read_bytes()).hexdigest(),
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),case=a.case,
        gamma=case['global_rescale_U_shift_modelled'],care_rows=len(care),official_salt_panels_run=0)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(form,indent=2)+'\n');print(json.dumps(form,indent=2),flush=True)


if __name__=='__main__':main()
