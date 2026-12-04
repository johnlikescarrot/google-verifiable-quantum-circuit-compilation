# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact dual certificates for algebraic degree of a fixed correction care map.

The degree claim concerns only the declared eight input bits. A circuit using
additional precomputed nonlinear wires, or a different permitted correction
table, is outside this claim. Native phase cleanup is also outside its scope.
"""
import argparse
import hashlib
import json
from pathlib import Path


def basis(vectors):
    rows={}
    for v in vectors:
        while v:
            p=v.bit_length()-1
            if p not in rows:rows[p]=v;break
            v^=rows[p]
    return rows


def reduce(v,rows):
    while v:
        p=v.bit_length()-1
        if p not in rows:return v
        v^=rows[p]
    return 0


def dual(columns,target):
    rows={}
    for value,rhs in [(v,0) for v in columns]+[(target,1)]:
        while value:
            p=value.bit_length()-1
            if p not in rows:rows[p]=(value,rhs);break
            v,r=rows[p];value^=v;rhs^=r
        assert value or not rhs
    w=0
    for p,(v,r) in sorted(rows.items()):
        if ((v&w).bit_count()&1)^r:w|=1<<p
    assert all((w&v).bit_count()%2==0 for v in columns)
    assert (w&target).bit_count()%2==1
    return w


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--contract',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    record=json.loads(a.contract.read_text());width=record['root_high_bits']+record['reflected_residual_high_bits']
    care=[i for i,n in enumerate(record['care_counts']) if n];values=[record['correction_table'][i] for i in care]
    targets=[sum(((v>>j)&1)<<i for i,v in enumerate(values)) for j in range(3)];results=[]
    for j,target in enumerate(targets):
        for degree in range(width+1):
            masks=[m for m in range(1<<width) if m.bit_count()<=degree]
            columns=[sum(((x&m)==m)<<i for i,x in enumerate(care)) for m in masks]
            bb=basis(columns)
            if not reduce(target,bb):break
        lower_masks=[m for m in range(1<<width) if m.bit_count()<degree]
        lower_columns=[sum(((x&m)==m)<<i for i,x in enumerate(care)) for m in lower_masks]
        witness=dual(lower_columns,target) if degree else 0
        selected=[care[i] for i in range(len(care)) if witness>>i&1]
        assert degree==0 or all(sum((x&m)==m for x in selected)%2==0 for m in lower_masks)
        assert degree==0 or sum((record['correction_table'][x]>>j)&1 for x in selected)%2==1
        results.append(dict(output_bit=j,minimum_completion_degree=degree,
            impossible_lower_degree=degree-1,annihilated_monomials=len(lower_masks),dual_care_assignments=selected))
    out=dict(notice=record.get('notice'),status='EXACT_FIXED_TABLE_ALGEBRAIC_DEGREE_DUAL_CERTIFICATES',input_bits=width,care_cells=len(care),
        source_contract_sha256=hashlib.sha256(a.contract.read_bytes()).hexdigest(),outputs=results,
        maximum_required_degree=max(r['minimum_completion_degree'] for r in results),
        scope='Only declared input bits and fixed table; excludes additional nonlinear precomputed controls and alternative accepted delta values.',
        native_circuit_built=False,official_panels_run=0)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps({k:v for k,v in out.items() if k!='outputs'}),flush=True)
    print(json.dumps([{'bit':r['output_bit'],'degree':r['minimum_completion_degree'],'dual_size':len(r['dual_care_assignments'])} for r in results]),flush=True)


if __name__=='__main__':main()
