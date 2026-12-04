#!/usr/bin/env python3
"""Random exact two-toggle screen for the AREF=.02 global mask completion.

The one-toggle rank-price neighborhood is flat/non-improving. This samples
pairs directly and prices the combined tensor updates, including interactions
where two word bits affect the same loader/output matrix.
"""
from __future__ import annotations
import json, random, sys, time
from pathlib import Path
import numpy as np
ROOT=Path('/home/user/work')
sys.path[:0]=[str(ROOT/'bundle/df_compiler/tools'),str(ROOT/'out/research')]
import loader_spec as ls
import dfarch_generic_loader_compiler as gc
import dfarch_generic_output_basis as gb
from dfarch_masked_word_anneal import amplitude_free_counts,toggle_tensor
SRC=ROOT/'out/candidates/affine4_relaxed_cache_k0_isabe_jacobi/submission.npz'
OUT=ROOT/'out/research/dfarch_masked_word_anneal'

def main():
    ap=__import__('argparse').ArgumentParser();ap.add_argument('--aref',type=float,default=.02);ap.add_argument('--pairs',type=int,default=300000);ap.add_argument('--seed',type=int,default=20261108);args=ap.parse_args();t0=time.monotonic()
    src=np.load(SRC);words=np.asarray(src['angle_words'],np.uint8);edges=np.asarray(src['tree_edges'],np.int64)
    kfree=amplitude_free_counts(words,edges,args.aref)
    moves=[(int(a),int(t),int(b)) for a,t,b in zip(*np.nonzero(np.stack([kfree>b for b in range(8)],axis=2)))]
    T=[ls.tensor_mod_free(gc.delta_bits(words,k)) for k in range(15)]
    R=[[gb.rank_cols(gb.pack_matrix(T[k][:,:,q])) for q in range(40)] for k in range(15)]
    base=sum(sum((r+1)//2 for r in row) for row in R)
    E=[toggle_tensor(a) for a in range(ls.L)]
    loc=[]
    for a,t,b in moves:
        k=t//5;q=(t%5)*8+b
        loc.append(((k,q,E[a]),) + ((((k+1,q,E[a]),) if k+1<15 else ())))
    rng=random.Random(args.seed);hist={};best=0;best_pair=None;best_trials=0;sample=[]
    # Keep independent evenly spread samples as a deterministic random screen.
    for i in range(args.pairs):
        i1=rng.randrange(len(moves));i2=rng.randrange(len(moves)-1)
        if i2>=i1:i2+=1
        effects={}
        for move_idx in (i1,i2):
            for k,q,e in loc[move_idx]:
                key=(k,q)
                effects[key]=e.copy() if key not in effects else effects[key]^e
        d=0
        for (k,q),e in effects.items():
            old=R[k][q];new=gb.rank_cols(gb.pack_matrix(T[k][:,:,q]^e))
            d+=((new+1)//2)-((old+1)//2)
        hist[d]=hist.get(d,0)+1
        if d<best:
            best=d;best_pair=(moves[i1],moves[i2]);best_trials=i
        if d<=-1 and len(sample)<100:sample.append({'delta':d,'moves':[moves[i1],moves[i2]]})
        if (i+1)%50000==0:print('pairs',i+1,'best_delta',best,flush=True)
    result={'method':'seeded random distinct two-toggle search using exact combined mixed-matrix rank updates',
            'AREF':args.aref,'free_angle_bits':len(moves),'free_fraction_all_angle_bits':len(moves)/(words.size*8),
            'baseline_rank_product_price':base,'pair_samples':args.pairs,'seed':args.seed,
            'pair_delta_histogram':{str(k):v for k,v in sorted(hist.items())},
            'best_pair_delta':best,'best_pair':best_pair,'best_pair_sample_index':best_trials,
            'negative_examples':sample,'elapsed_s':time.monotonic()-t0}
    OUT.mkdir(parents=True,exist_ok=True);(OUT/f'pair_screen_aref_{args.aref:g}.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ('baseline_rank_product_price','pair_samples','best_pair_delta','best_pair','pair_delta_histogram','elapsed_s')},indent=2))
if __name__=='__main__':main()
