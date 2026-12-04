"""Fit seed-tag bits as small sums of products of shared affine signals."""
import json
import random
import sys
import numpy as np
from tag_piecewise import HERE,interpolate,options,joint_chart


def trial(rng,opts,features,n,order,max_total):
    remaining=list(opts);fits=[];spent=0
    for bit in order:
        ones=sum(1<<j for j in range(8) if j>>bit&1)
        forced=[j for j,x in enumerate(remaining) if not x&ones or not x&~ones]
        targets=[int(bool(remaining[j]&ones)) for j in forced]
        best=None
        for attempt in range(6):
            full=features.copy();sel=[]
            for count in range(min(8,max_total-spent)+1):
                coef=interpolate([full[j] for j in forced],targets)
                if coef is not None:
                    d=[(coef>>(j*n))&((1<<n)-1) for j in range(count+1)]
                    bits=[(x&coef).bit_count()%2 for x in full]
                    if best is None or count<best[0]:best=(count,sel.copy(),d,bits)
                    break
                if best and count>=best[0]-1:break
                flag=rng.getrandbits(n)
                sel.append(flag)
                full=[a|((v<<((count+1)*n)) if (v&flag).bit_count()%2 else 0) for a,v in zip(full,features)]
        if best is None:return None
        count,sel,coeff,vals=best
        remaining=[v&(ones if out else ~ones) for v,out in zip(remaining,vals)]
        assert all(remaining)
        fits.append(dict(output=bit,xor=coeff[0],products=list(zip(sel,coeff[1:]))))
        spent+=count
    return spent,fits,[x.bit_length()-1 for x in remaining]


def run(limit):
    a=np.load(HERE/'expanded_tags.npz');mask=np.arange(32)[:,None]^a['native'].astype(int)
    good=a['restored']&(a['margin']>28660648)&(mask<8)
    chart,features=joint_chart(a,good);opts=list(options(a,good));rng=random.Random(378142)
    out=HERE/'tag_bilinear_best.json'
    best=100
    if out.exists():best=json.loads(out.read_text())['products_per_port']
    for step in range(limit):
        k=rng.randrange(len(opts));duo,allowed=opts[k];order=[0,1,2];rng.shuffle(order)
        obj=trial(rng,allowed,features,len(chart),order,best-1)
        if obj is None or obj[0]>=best:continue
        best,code,tags=obj
        for i,v in enumerate(features):
            z=0
            for f in code:
                b=(f['xor']&v).bit_count()%2
                for p,q in f['products']:
                    b^=(((p&v).bit_count()%2)*((q&v).bit_count()%2))
                z |= b<<f['output']
            assert z==tags[i] and (allowed[i]>>z)&1
        r=dict(products_per_port=best,decoders=duo,joint_inputs=[(x,y) for x,y,_ in chart],
               network=code,chosen_seed_xors=tags,folded_input_count=255,complete_circuit=False,
               only_active_in_folded_sector=True,search_stage=step)
        out.write_text(json.dumps(r,separators=(',',':'))+'\n')
        print('elite',step,best,[len(c['products']) for c in code],flush=True)


if __name__=='__main__':
    run(int(sys.argv[1]))
