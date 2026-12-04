"""Evolve piecewise-affine seed encoders shared by the two folded Q42 ports."""
from collections import Counter
import itertools
import json
import random
import sys
import numpy as np
from tag_encoder import HERE, SEED, pack, parity, unpackmask
from shared import Basis


def joint_chart(a,g):
    ix=np.arange(255)
    k=(21-np.floor(np.log2(ix+1)).astype(int))//2
    left=a['inlet'].copy()
    right=a['inverse'][g.argmax(axis=0),ix].copy()
    right &= ~np.uint64(7<<22|1<<35)
    right |= ((k&7)<<22 | (k>>3)<<35).astype('u8')
    left|=np.uint64(1<<42);right|=np.uint64(1<<42)
    A=[j for j in range(43) if j not in {13,*SEED[:3]}]
    B=[j for j in range(43) if j not in {34,*SEED[:3]}]
    bas=Basis();shared=Basis()
    for j in A:bas.insert(pack((left>>j)&1),1<<j)
    chart=[]
    for j in B:
        f=pack((right>>j)&1)
        co=bas.express(f)
        if co is None:
            bas.insert(f,1<<(43+j));continue
        ma=co&((1<<43)-1);mb=(co>>43)^(1<<j)
        target=pack(parity(left,ma))
        if shared.express(target) is not None:continue
        assert target==pack(parity(right,mb))
        shared.insert(target,1)
        chart.append((ma,mb,target))
    features=[sum(((v>>i)&1)<<j for j,(_,_,v) in enumerate(chart)) for i in ix.tolist()]
    return chart,features


def options(a,good):
    root='tag_exact_28660648_orbit038'
    cfg=json.loads((HERE/f'{root}_pins.json').read_text())
    for row in (HERE/f'{root}.sol').read_text().splitlines():
        left,right,la,ra=map(int,row.split())
        masks=[unpackmask(d,c['dynamic'])^unpackmask(s,c['constant_on_tags'])
               for d,s,c in zip((left,right),(la,ra),cfg)]
        ok=good.copy()
        label=np.arange(255)<63
        for tab,w in zip(('angular','inverse'),masks):
            ok &= parity(a[tab],w&((1<<42)-1))==(label^bool(w>>42))[None,:]
        masks8=np.zeros(255,np.uint16)
        for t in range(32):
            ups=t^a['native'].astype(int);valid=ok[t]&(ups<8)
            masks8 |= np.where(valid,1<<(ups&7),0).astype('u2')
        assert np.all(masks8)
        yield masks,masks8.tolist()


def interpolate(xs,ys):
    basis={}
    for row,y in zip(xs,ys):
        while row and row.bit_length() in basis:
            w,bit=basis[row.bit_length()]
            row^=w;y^=bit
        if not row:
            if y:return None
        else:basis[row.bit_length()]=row,y
    mask=0
    for k,(r,b) in sorted(basis.items()):
        if (r&mask).bit_count()%2!=b:mask|=1<<(k-1)
    return mask


def fit(sel,num,opts,features,axis):
    cell=[sum(((x&f).bit_count()%2)<<j for j,f in enumerate(sel)) for x in features]
    rem=list(opts);forms=[];gates=0
    for b in axis:
        ones=sum(1<<z for z in range(8) if z&(1<<b))
        costs=[]
        for addr in range(1<<num):
            rows=[i for i,v in enumerate(cell) if v==addr and (not rem[i]&ones or not rem[i]&~ones)]
            coef=interpolate([features[i] for i in rows],[int(bool(rem[i]&ones)) for i in rows])
            if coef is None:return None
            costs.append(coef)
        for i,(c,x) in enumerate(zip(cell,features)):
            val=(costs[c]&x).bit_count()%2
            rem[i]&=ones if val else ~ones
        assert all(rem)
        coeff=costs.copy()
        for j in range(num):
            for s in range(1<<num):
                if s>>j&1:coeff[s]^=coeff[s^(1<<j)]
        gates+=sum(c!=0 for c in coeff[1:])
        forms.append(coeff)
    assert all(x.bit_count()==1 for x in rem)
    tags=[x.bit_length()-1 for x in rem]
    return gates,forms,tags


def run(trials):
    a=np.load(HERE/'expanded_tags.npz')
    delta=np.arange(32)[:,None]^a['native'].astype(int)
    good=a['restored']&(a['margin']>28660648)&(delta<8)
    chart,features=joint_chart(a,good);n=len(chart)
    choice=list(options(a,good))
    rng=random.Random(2179)
    best=None;hist=Counter()
    for step in range(trials):
        num=2+(step%3!=0)+(step%7==0)
        cand=rng.randrange(len(choice))
        dec,opts=choice[cand]
        # Alternate very sparse input parities and dense hashing of chart coordinates.
        flags=[(1<<rng.randrange(n)) if step%4==0 else rng.getrandbits(n) for _ in range(num)]
        if len(set(flags))!=num:continue
        axis=list(range(3));rng.shuffle(axis)
        hit=fit(flags,num,opts,features,axis)
        if hit is None:continue
        gates,forms,tags=hit
        score=gates+sum(any(f[mask] for f in forms) for mask in range(1,1<<num) if mask.bit_count()>=2)
        hist[(num,score)]+=1
        if best is None or score<best['nonlinear_terms_per_port']:
            best=dict(parent='orbit038',decoder_row=cand,decoders=dec,per_input_delta=tags,
                      joint_capacity=n,common_chart=[(x,y) for x,y,_ in chart],
                      selector_inputs=flags,axis=axis,selector_polynomials=forms,
                      nonlinear_terms_per_port=score,folded_inputs=255,
                      complete_circuit=False,applies_only_in_folded_sector=True)
            (HERE/'tag_piecewise_best.json').write_text(json.dumps(best,separators=(',',':'))+'\n')
            print('elite',step,num,score,axis,dec,flush=True)
    print('evaluated',trials,'feasible_histogram',dict(hist),'common dimensions',n,flush=True)


if __name__=='__main__':
    run(int(sys.argv[1]))
