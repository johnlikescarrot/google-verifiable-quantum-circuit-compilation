# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Price-free numerical feasibility screen for a root/residual seed correction.

Each table is conditioned only on stated high bits.  Native synthesis, exact
phase accuracy and all-branch verification are separate requirements.
"""
import argparse
import json
import time
from pathlib import Path
import numpy as np
import precision_sensitivity as ps
import root11_tables as tb
from root11_product import balanced_u11,product_word11_coefficient,signed_u

NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--table',choices=('nearest','existing'),default='nearest')
    ap.add_argument('--kernel',choices=('bounded','single'),default='bounded');ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--seed-mode',choices=('rounded','template'),default='rounded')
    ap.add_argument('--coefficient-file',type=Path)
    a=ap.parse_args();start=time.time();_,_,o=ps.ra.load_everything()
    roots=np.arange(2048,dtype=np.int64)
    extra_bits=0;coefficient_record=None
    physical=product_word11_coefficient;closed_form=balanced_u11
    if a.coefficient_file:
        import root11_fine_coefficient as fine
        coefficient_record=json.loads(a.coefficient_file.read_text());extra_bits=coefficient_record['coefficient_extra_bits']
        C=np.asarray(coefficient_record['C'],np.int64);seeds=np.asarray(coefficient_record['base_seed'],np.int64)
        a.seed_mode=coefficient_record['seed_mode'];a.kernel=coefficient_record['kernel'];a.table='provided'
        physical=lambda c,s,h:fine.product(c,s,h,extra_bits)
        closed_form=lambda c,s,h:fine.balanced(c,s,h,extra_bits)
    else:
        C=np.rint(2.0**37/(2*roots+4097).astype(float)**2).astype(np.int64) if a.table=='nearest' else tb.coefficient_table(o._model.MODEL,a.kernel)
        seeds=tb.seed_table(C,a.seed_mode)
    x=np.arange(1,3133453,dtype=np.int64);leading=np.searchsorted(1<<np.arange(22,dtype=np.int64),x,side='right')-1
    k=(21-leading)//2;n=x<<(2*k);q=np.sqrt(4*n).astype(np.int64)
    assert np.all(q*q<=4*n) and np.all(4*n<(q+1)*(q+1))
    v=q-2048;d=2*q+1;h=(16*n-d*d)//16
    base=closed_form(C[v],seeds[v],h)
    target=(2.0**24)*d/np.sqrt(n)-2.0**26;tol=(1+target/(2.0**26))*4
    reflected=h^(h>>10);assert reflected.min()>=0 and reflected.max()<1024
    deltas=np.arange(7,dtype=np.int64);invalid=[]
    for delta in deltas:
        ss=seeds[v]+delta;ww=physical(C[v],ss,h)
        invalid.append((signed_u(ww)!=base+delta)|(((((ww>>15)^(ww>>14))&1)!=1))|(ss<-16)|(ss>=16))
    rows=[];a.out.mkdir(parents=True,exist_ok=True)
    for rb in (1,2,3,4):
        for hb in (2,3,4):
            region=((v>>(11-rb))<<hb)|(reflected>>(10-hb));cells=1<<(rb+hb)
            low=np.full(cells,-np.inf);high=np.full(cells,np.inf);counts=np.bincount(region,minlength=cells);care=counts>0
            np.maximum.at(low,region,target-base-tol);np.minimum.at(high,region,target-base+tol)
            mid=np.zeros(cells);mid[care]=(low[care]+high[care])/2
            allowed=np.asarray([np.bincount(region,weights=bad,minlength=cells)==0 for bad in invalid])
            best=None
            for phase in np.arange(-1024,1024)/1024:
                margins=np.minimum(high[None,:]-deltas[:,None]-phase,deltas[:,None]+phase-low[None,:])
                margins[~allowed]=-np.inf
                choice=np.argmax(margins,axis=0);correction=deltas[choice]
                margin=float(margins[choice,np.arange(cells)][care].min())
                if best is None or margin>best[0]:best=(margin,phase,correction.copy())
            margin,phase,correction=best;correction[~care]=0
            seed=seeds[v]+correction[region];word=physical(C[v],seed,h);u=signed_u(word)
            closed=base+correction[region]
            err=(u+phase*(1+u/(2.0**26))-target)/tol;worst=int(np.argmax(np.abs(err)))
            row={'notice':NOTICE,'status':'NUMERICAL_ROOT11_HIGH_BIT_SEED_TABLE_ONLY','coefficient_table':a.table,'kernel':a.kernel,
                'seed_mode':a.seed_mode,
                'coefficient_extra_bits':extra_bits,
                'coefficient_file':str(a.coefficient_file) if a.coefficient_file else None,
                'A':coefficient_record.get('A') if coefficient_record else None,
                'S':coefficient_record.get('S') if coefficient_record else None,
                'root_high_bits':rb,'reflected_residual_high_bits':hb,'care_cells':int(care.sum()),'total_cells':cells,
                'region_formula':'((v >> (11-root_high_bits)) << reflected_residual_high_bits) | ((h ^ (h >> 10)) >> (10-reflected_residual_high_bits))',
                'correction_table':correction.tolist(),'care_counts':counts.tolist(),
                'allowed_corrections_per_cell':[deltas[allowed[:,i]].tolist() for i in range(cells)],
                'C':C.tolist(),'base_seed':seeds.tolist(),
                'global_rescale_U_shift_modelled':float(phase),'linear_U_margin_before_scale_cross_term':float(margin),
                'seed_range':[int(seed.min()),int(seed.max())],'seed_five_bits_valid':bool(np.all((seed>=-16)&(seed<16))),
                'product_formula_mismatches':int(np.sum(u!=closed)),
                'product_top_retirement_failures':int(np.sum((((word>>15)^(word>>14))&1)!=1)),
                'accuracy_failures':int(np.sum(np.abs(err)>1)),'worst_error_over_tolerance':float(np.abs(err[worst])),
                'worst_x':worst+1,'native_circuit_built':False,'full_official_domain_inputs':len(x),'official_panels_run':0,'seconds':time.time()-start}
            file=a.out/f'r{rb}_h{hb}.json';file.write_text(json.dumps(row,indent=2)+'\n')
            concise={key:val for key,val in row.items() if key not in ('notice','A','S','C','base_seed','care_counts','correction_table','region_formula','allowed_corrections_per_cell')}
            concise['file']=str(file);rows.append(concise);print(json.dumps(concise),flush=True)
    (a.out/'summary.json').write_text(json.dumps({'notice':NOTICE,'rows':rows},indent=2)+'\n')


if __name__=='__main__':main()
