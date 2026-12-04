# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Care-set search for in-place high-S to high-A register conversion.

Searches fixed permutations P of three S bits followed by XOR f(retained low
bits). These are reversible on all states; the desired conversion is required
on all128 table rows. Native synthesis and branch proof remain separate.
"""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import numpy as np


def permutation_and_correction(sh,ah,low):
    edges=[[] for _ in range(8)]
    groups={}
    for s,a,l in zip(sh,ah,low):groups.setdefault(int(l),[]).append((int(s),int(a)))
    for group in groups.values():
        s0,a0=group[0]
        for s,a in group[1:]:edges[s0].append((s,a0^a));edges[s].append((s0,a0^a))
    rel=[None]*8;components=[]
    for root in range(8):
        if rel[root] is not None:continue
        rel[root]=0;stack=[root];component=[]
        while stack:
            s=stack.pop();component.append(s)
            for t,d in edges[s]:
                q=rel[s]^d
                if rel[t] is None:rel[t]=q;stack.append(t)
                elif rel[t]!=q:return None
        if len(set(rel[s] for s in component))!=len(component):return None
        components.append(component)
    components.sort(key=len,reverse=True);mapping=[None]*8
    def assign(i,used):
        if i==len(components):return True
        for bias in range(8):
            values=[rel[s]^bias for s in components[i]]
            if any(v in used for v in values):continue
            for s,v in zip(components[i],values):mapping[s]=v
            if assign(i+1,used|set(values)):return True
        return False
    if not assign(0,set()):return None
    correction={l:group[0][1]^mapping[group[0][0]] for l,group in groups.items()}
    assert all(mapping[int(s)]^correction[int(l)]==int(a) for s,a,l in zip(sh,ah,low))
    return mapping,correction


def min_degree_care(care,width):
    keys=sorted(care);target=[sum(((care[x]>>j)&1)<<i for i,x in enumerate(keys)) for j in range(3)]
    for degree in range(width+1):
        masks=[m for m in range(1<<width) if m.bit_count()<=degree];basis={}
        for j,m in enumerate(masks):
            value=sum(((x&m)==m)<<i for i,x in enumerate(keys));recipe=1<<j
            while value:
                pivot=value.bit_length()-1
                if pivot not in basis:basis[pivot]=(value,recipe);break
                v,r=basis[pivot];value^=v;recipe^=r
        recipes=[]
        for value in target:
            recipe=0
            while value:
                pivot=value.bit_length()-1
                if pivot not in basis:break
                v,r=basis[pivot];value^=v;recipe^=r
            if value:break
            recipes.append([m for j,m in enumerate(masks) if recipe>>j&1])
        if len(recipes)==3:
            nonlinear=sorted(set(m for recipe in recipes for m in recipe if m.bit_count()>1))
            return dict(degree=degree,output_monomials=recipes,nonlinear_monomials=nonlinear,
                        unshared_AND_upper_bound=sum(m.bit_count()-1 for m in nonlinear))
    raise AssertionError('all complete tables admit an ANF')


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--contract',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    record=json.loads(a.contract.read_text());A=np.asarray(record['A'],np.int64);S=np.asarray(record['S'],np.int64);address=np.arange(128)
    candidates=[(f'A{j}',(A>>j)&1) for j in range(6,11)]+[(f'address{j}',(address>>j)&1) for j in range(6)]
    sh=(S>>4)&7;ah=(A>>11)&7;found=[];checked=0
    for width in range(6):
        for subset in itertools.combinations(range(len(candidates)),width):
            low=sum((candidates[j][1]<<i for i,j in enumerate(subset)),np.zeros(128,np.int64));checked+=1
            result=permutation_and_correction(sh,ah,low)
            if result is None:continue
            perm,care=result;description=dict(inputs=[candidates[j][0] for j in subset],permutation=perm,
                correction_care=care,correction_synthesis=min_degree_care(care,width),
                permutation_synthesis=min_degree_care(dict(enumerate(perm)),3))
            found.append(description)
        if found:break
    found.sort(key=lambda r:(r['correction_synthesis']['unshared_AND_upper_bound'],r['correction_synthesis']['degree'],r['permutation_synthesis']['unshared_AND_upper_bound']))
    conditional=[];conditional_checked=0
    for width in range(6):
        for subset in itertools.combinations(range(len(candidates)),width):
            low=sum((candidates[j][1]<<i for i,j in enumerate(subset)),np.zeros(128,np.int64));conditional_checked+=1
            care={};inverse={};valid=True
            for s,a0,l in zip(sh,ah,low):
                key=int(s)|(int(l)<<3);reverse=int(a0)|(int(l)<<3)
                if (key in care and care[key]!=int(a0)) or (reverse in inverse and inverse[reverse]!=int(s)):
                    valid=False;break
                care[key]=int(a0);inverse[reverse]=int(s)
            if valid:
                conditional.append(dict(inputs=['S4','S5','S6']+[candidates[j][0] for j in subset],
                    packed_input_order='S4,S5,S6 then listed low inputs',forward_care=care,inverse_care=inverse,
                    forward_ANF=min_degree_care(care,width+3),inverse_ANF=min_degree_care(inverse,width+3)))
        if conditional:break
    conditional.sort(key=lambda z:(z['forward_ANF']['unshared_AND_upper_bound']+z['inverse_ANF']['unshared_AND_upper_bound']))
    out=dict(notice=record.get('notice'),status='EXACT128_ROW_HIGH_S_TO_HIGH_A_CARE_CONVERSION_SEARCH_ONLY',
        contract_sha256=hashlib.sha256(a.contract.read_bytes()).hexdigest(),subsets_tested=checked,
        minimum_low_input_count=len(found[0]['inputs']) if found else None,results=found,
        conditional_subsets_tested=conditional_checked,conditional_reversible_cares=conditional,native_circuit_built=False)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps({k:v for k,v in out.items() if k not in ['results','conditional_reversible_cares']}),flush=True)
    for row in conditional[:3]:print(json.dumps(row),flush=True)
    for row in found[:5]:print(json.dumps(row),flush=True)


if __name__=='__main__':main()
