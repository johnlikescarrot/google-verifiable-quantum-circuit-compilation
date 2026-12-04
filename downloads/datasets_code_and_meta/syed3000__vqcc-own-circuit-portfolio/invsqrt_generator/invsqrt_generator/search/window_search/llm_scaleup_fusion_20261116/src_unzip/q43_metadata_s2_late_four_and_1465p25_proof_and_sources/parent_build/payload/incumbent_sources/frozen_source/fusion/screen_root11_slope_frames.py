# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Finite exact phase-grid selection of reversible low-slope/address frames.

For two selected address bits, require the two low slope bits to be a fixed
invertible linear map of those bits, plus a function of the other five bits.
This preserves address information. It does not assert a cheap native frame.
"""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import numpy as np
import root11_fine_coefficient as fine
import precision_sensitivity as ps


def metadata_checker():
    variant,_,_=ps.ra.load_everything();base=variant.install()['lifecycle'].baseline
    initial=np.asarray([base.H3_INITIAL.evaluate_bits(i) for i in range(64)])
    current=np.asarray([base.H3_CURRENT.evaluate_bits(i) for i in range(64)])
    high=np.asarray([base.H4_PLAN.evaluate_bits(i) for i in range(8)])
    def check(A,S,C,v):
        A=A>>1;S=S>>1;C=C>>1
        c9,c10,c11,c12=((C>>j)&1 for j in (9,10,11,12));h0,h1,h2,h3,h4=((S>>j)&1 for j in range(1,6))
        init=initial[((A>>10)&1)|(((A>>11)&1)<<1)|(((A>>12)&1)<<2)|(h2<<3)|(((v>>9)&1)<<4)|(((v>>10)&1)<<5)]
        curr=current[c9|(c10<<1)|(c11<<2)|(c12<<3)|(h2<<4)|(((v>>9)&1)<<5)]
        hi=high[c11|(c12<<1)|(h3<<2)]
        root=c10^c11^c12^((c10^((v>>9)&1))&(c11^((v>>9)&1)))
        inv=c10^c11^c12^((c9^c11)&(c9^h1))^((c9^c10^c11^h1)&(c10^h0)&(c9^c10^c11^c12^h0^h1))
        return np.all((init==h3)&(curr==h3)&(hi==h4)&(root==((v>>10)&1))&(inv==h2))
    return check


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--grid',type=Path,required=True)
    ap.add_argument('--contract',type=Path,required=True);ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--preserve-metadata',action='store_true');a=ap.parse_args()
    d=np.load(a.grid);base=d['Cbase'];offsets=d['offsets'];margins=d['relative_margins'].copy();margins[d['physical_invalid_counts']>0]=-np.inf
    contract=json.loads(a.contract.read_text());assert contract['coefficient_extra_bits']==1
    r=np.arange(16);options=[];valid_metadata=metadata_checker() if a.preserve_metadata else None;metadata_rejections=0
    for address in range(128):
        v=np.arange(address*16,address*16+16);best=[None]*4
        for slope in range(128):
            f=np.zeros(16,np.int64)
            for i in range(4):
                shift=3-i;sign=(r>>i)&1
                carry=(((slope>>shift)&1)*(1-sign)+((slope>>(shift-1))&1)*sign) if shift else (slope&1)*(1-sign)
                f+=(1-2*sign)*((slope>>(shift+1))+carry)
            for first in base[v[0]]+offsets:
                intercept=int(first-f[0]);c=intercept+f;ix=c-base[v]-offsets[0]
                if not 0<=intercept<16384 or np.any((ix<0)|(ix>=len(offsets))):continue
                if valid_metadata is not None and not valid_metadata(intercept,slope,c,v):
                    metadata_rejections+=1;continue
                z=margins[v,ix]
                if not np.all(np.isfinite(z)):continue
                key=(float(z.min()),float(z.mean()));residue=slope%4
                if best[residue] is None or key>best[residue][0]:best[residue]=(key,intercept,slope,c.copy())
        assert any(v is not None for v in best),(address,best)
        options.append(best)
    a.out.mkdir(parents=True,exist_ok=True);results=[]
    def quality(choice):
        if any(q is None for q in choice):return (-float('inf'),-float('inf'))
        return (min(q[0][0] for q in choice),sum(q[0][1] for q in choice))
    def save(name,chosen,metadata):
        if any(q is None for q in chosen):
            results.append(dict(name=name,positive_rows=sum(q is not None and q[0][0]>=0 for q in chosen),
                minimum_relative_margin=None,frame=metadata,emitted=False,
                infeasible_metadata_addresses=[i for i,q in enumerate(chosen) if q is None]))
            return
        AA=[q[1] for q in chosen];SS=[q[2] for q in chosen];CC=np.concatenate([q[3] for q in chosen]);mm=[q[0][0] for q in chosen]
        rec=dict(contract);rec.update(status='EXACT_GRID_REVERSIBLE_SLOPE_ADDRESS_FRAME_MODEL_ONLY',A=AA,S=SS,C=CC.tolist(),
            base_seed=fine.seed_values(CC,1,contract.get('seed_mode','template')).tolist(),frame=metadata,
            rows_with_nonnegative_margin=sum(q>=0 for q in mm),minimum_fixed_angle_relative_margin=min(mm),
            grid_sha256=hashlib.sha256(a.grid.read_bytes()).hexdigest(),native_frame_built=False)
        rec.update(preserves_all_five_inherited_high_metadata_predicates=a.preserve_metadata,metadata_rejections=metadata_rejections)
        (a.out/(name+'.json')).write_text(json.dumps(rec,indent=2)+'\n')
        results.append(dict(name=name,positive_rows=rec['rows_with_nonnegative_margin'],minimum_relative_margin=min(mm),frame=metadata,emitted=True))
    for j in range(7):
        selected=[None]*128;biases=[]
        for address in range(128):
            if address>>j&1:continue
            pair=address|(1<<j);candidates=[]
            for b in range(2):
                choice=(options[address][2*b],options[pair][2*(1-b)])
                mm,mean=quality(choice);candidates.append((mm,mean,b,choice))
            _,_,b,choice=max(candidates,key=lambda q:q[:2]);selected[address],selected[pair]=choice;biases.append([address,b])
        save('one_bit_'+str(j),selected,dict(type='even_S0_and_reversible_S1',address_bit=j,biases=biases))
    matrices=[(u,v) for u in range(1,4) for v in range(1,4) if u!=v]
    for i,j in itertools.combinations(range(7),2):
        block_bases=[a0 for a0 in range(128) if not ((a0>>i)&1 or (a0>>j)&1)]
        best=None
        for u,v in matrices:
            selected=[None]*128;biases=[];minima=[];means=[]
            for start in block_bases:
                addresses=[start|((q&1)<<i)|((q>>1)<<j) for q in range(4)];candidates=[]
                for b in range(4):
                    residue=[(((u&q).bit_count()&1)|(((v&q).bit_count()&1)<<1))^b for q in range(4)]
                    choice=[options[addresses[q]][residue[q]] for q in range(4)]
                    mm,mean=quality(choice);candidates.append((mm,mean,b,choice))
                mm,mean,b,choice=max(candidates,key=lambda q:q[:2]);minima.append(mm);means.append(mean);biases.append([start,b])
                for address,z in zip(addresses,choice):selected[address]=z
            key=(min(minima),sum(means))
            if best is None or key>best[0]:best=(key,selected,(u,v),biases)
        _,selected,matrix,biases=best
        save(f'two_bits_{i}_{j}',selected,dict(type='two_bit_linear_frame',address_bits=[i,j],matrix_row_masks=matrix,biases=biases))
    results.sort(key=lambda r:r['minimum_relative_margin'] if r['minimum_relative_margin'] is not None else -1e100,reverse=True)
    (a.out/'summary.json').write_text(json.dumps(dict(status='FINITE_FRAME_GRID_SCREEN',results=results),indent=2)+'\n')
    for result in results[:8]:print(json.dumps({k:v for k,v in result.items() if k!='frame'}),flush=True)


if __name__=='__main__':main()
