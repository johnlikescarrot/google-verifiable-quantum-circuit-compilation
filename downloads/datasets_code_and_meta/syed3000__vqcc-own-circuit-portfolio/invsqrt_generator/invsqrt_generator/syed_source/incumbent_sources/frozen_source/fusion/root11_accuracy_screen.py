# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Full official-input numerical screen of relaxed root11 linear products.

This is a numerical architecture screen, not a native circuit or branch proof.
The multiplier is rounded once here; its feasibility must not be attributed
to a consuming native product with different intermediate rounding.
"""
import argparse
import json
import time
from pathlib import Path
import numpy as np

NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--coefficient-step',type=int,default=2,choices=(1,2))
    ap.add_argument('--product',choices=('single','balanced'),default='single')
    ap.add_argument('--correction',choices=('none','quadratic','quartile','octile'),default='none')
    a=ap.parse_args();start=time.time()
    x=np.arange(1,3133453,dtype=np.int64)
    leading=np.searchsorted(1<<np.arange(22,dtype=np.int64),x,side='right')-1
    exponent=(21-leading)//2;n=x<<(2*exponent)
    q=np.sqrt(4*n).astype(np.int64)
    assert np.all(q*q<=4*n) and np.all(4*n<(q+1)*(q+1))
    v=q-2048;d=2*q+1;h=(16*n-d*d)//16
    z=(16*n-d*d)/16
    target_u=(2.0**24)*d/np.sqrt(n)-2.0**26
    tolerance_u=(1+target_u/(2.0**26))*4
    roots=np.arange(2048,dtype=np.int64);ds=2*(roots+2048)+1
    cf=(2.0**37)/(ds.astype(float)**2)
    base_c=a.coefficient_step*np.rint(cf/a.coefficient_step).astype(np.int64)
    rows=[];best_margin=np.full(2048,-np.inf);best_c=np.zeros(2048,np.int64);best_seed=np.zeros(2048,np.int64)
    best_global=None
    def product(c):
        if a.product=='single':return (c*(2*h+1)+256)//512
        fsum=np.zeros(len(h),np.int64);qbits=h+1024
        for i in range(11):
            term=((c+(1<<(7-i)))>>(8-i)) if i<8 else c if i==8 else 2*c+1 if i==9 else 4*c
            fsum+=(2*((qbits>>i)&1)-1)*term
        return fsum//2
    def correction(u):
        if a.correction=='none':return 0
        if a.correction=='quadratic':return (3*u*u+(1<<26))>>27
        shift=12 if a.correction=='quartile' else 11
        midpoint=((u>>shift)<<shift)+(1<<(shift-1))
        return (3*midpoint*midpoint+(1<<26))>>27
    for delta in range(-8,9,a.coefficient_step):
        cs=base_c+delta;c=cs[v]
        rounded_product=product(c)
        f=(16-(ds*ds)%16)/16
        conventional_seed=np.rint(-cs*(f-.5)/256).astype(np.int64)
        original_u=conventional_seed[v]-rounded_product
        seed_target=target_u+rounded_product-correction(original_u)
        lower=np.full(2048,-np.inf);upper=np.full(2048,np.inf)
        np.maximum.at(lower,v,seed_target-tolerance_u)
        np.minimum.at(upper,v,seed_target+tolerance_u)
        seed=np.rint((lower+upper)/2).astype(np.int64)
        fitted_u=seed[v]-rounded_product
        actual_margin=tolerance_u-np.abs(fitted_u+correction(fitted_u)-target_u)
        actual_margin[(fitted_u<-16384)|(fitted_u>=16384)]=-1e20
        margin=np.full(2048,np.inf);np.minimum.at(margin,v,actual_margin)
        good=(margin>best_margin)&(seed>=-16)&(seed<16)
        best_margin[good]=margin[good];best_c[good]=cs[good];best_seed[good]=seed[good]
        u=original_u+correction(original_u)
        # A global endpoint angle rescale acts like a uniform U shift, with
        # the exactly modelled small U-dependent cross term below.
        lower_scale=np.max((target_u-tolerance_u-u)/(1+u/(2.0**26)))
        upper_scale=np.min((target_u+tolerance_u-u)/(1+u/(2.0**26)))
        shift=(lower_scale+upper_scale)/2
        errors=(u+shift*(1+u/(2.0**26))-target_u)/tolerance_u
        worst=int(np.argmax(np.abs(errors)))
        row={'C_offset':delta,'independent_seed_feasible_roots':int(np.sum(margin>=0)),
            'independent_seed_minimum_U_margin':float(margin.min()),'seed_range':[int(seed.min()),int(seed.max())],
            'global_scale_U_shift':float(shift),'global_scale_feasible_U_interval':[float(lower_scale),float(upper_scale)],
            'global_scale_accuracy_failures':int(np.sum(np.abs(errors)>1)),
            'global_scale_worst_error_over_tolerance':float(np.abs(errors[worst])),
            'global_scale_worst_x':worst+1}
        rows.append(row);print(json.dumps(row),flush=True)
        if best_global is None or row['global_scale_worst_error_over_tolerance']<best_global['global_scale_worst_error_over_tolerance']:
            best_global=row
    chosen_c=best_c[v]
    chosen_u=best_seed[v]-product(chosen_c)
    chosen_u+=correction(chosen_u)
    errors=(chosen_u-target_u)/tolerance_u;worst=int(np.argmax(np.abs(errors)))
    result={'notice':NOTICE,'status':'NUMERICAL_RELAXED_SINGLE_ROUND_PRODUCT_SCREEN_ONLY',
        'full_official_domain_inputs':len(x),'root_rows':2048,'root_bits':11,'seed_bits':5,'residual_bits':11,
        'all_root_boundaries_integer_checked':True,'coefficient_step':a.coefficient_step,'product':a.product,'correction':a.correction,
        'independent_root_C_and_seed_allowed':True,'native_rounding_unchecked':True,
        'phase_quantization_and_endpoint_unchecked':True,'native_circuit_built':False,
        'model_equations':{'Q':'floor(sqrt(4*n))','h':'floor((16*n-(2*Q+1)^2)/16)',
            'P':'(2^39+2^13*U)/(2*Q+1)','U':'seed-round(C*(h+1/2)/256)'},
        'rows':rows,'best_global_scale':best_global,
        'independent_root_fit':{'feasible_roots':int(np.sum(best_margin>=0)),
            'minimum_U_margin':float(best_margin.min()),'accuracy_failures':int(np.sum(np.abs(errors)>1)),
            'worst_error_over_tolerance':float(np.abs(errors[worst])),'worst_x':worst+1,
            'C':best_c.tolist(),'seed':best_seed.tolist()},
        'official_panels_run':0,'seconds':time.time()-start}
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('rows','independent_root_fit')}),flush=True)
    print(json.dumps({k:v for k,v in result['independent_root_fit'].items() if k not in ('C','seed')}),flush=True)


if __name__=='__main__':main()
