#!/usr/bin/env python3
"""Global amplitude-masked angle-bit completion search.

Every allowed word-bit toggle affects exactly two adjacent XOR loaders. The
objective is the sum of exact per-output mixed-matrix rank product prices
sum ceil(rank/2), updated incrementally. This is a compiler-price probe only:
weights are not refit and the resulting words are not claimed accurate.
"""
from __future__ import annotations
import json, math, random, sys, time
from pathlib import Path
import numpy as np

ROOT=Path('/home/user/work')
sys.path[:0]=[str(ROOT/'bundle/df_compiler/tools'),str(ROOT/'out/research')]
import loader_spec as ls
import dfarch_generic_loader_compiler as gc
import dfarch_generic_output_basis as gb

SRC=ROOT/'out/candidates/affine4_relaxed_cache_k0_isabe_jacobi/submission.npz'
OUT=ROOT/'out/research/dfarch_masked_word_anneal'

def amplitude_free_counts(words, edges, aref):
    n=len(words); state=np.zeros((n,76),np.float64);state[:,0]=1.
    amps=np.zeros((n,len(edges)),np.float64)
    for t,(pp,cc) in enumerate(edges):
        p,c=int(pp),int(cc);amps[:,t]=np.abs(state[:,p])
        th=np.pi*words[:,t].astype(np.float64)/128.
        vp,vc=state[:,p].copy(),state[:,c].copy()
        state[:,p]=np.cos(th)*vp-np.sin(th)*vc
        state[:,c]=np.sin(th)*vp+np.cos(th)*vc
    kfree=np.zeros(amps.shape,np.uint8);nz=amps>0
    kfree[nz]=np.maximum(0,np.floor(np.log2(aref/amps[nz])).astype(np.int16)).astype(np.uint8)
    kfree[~nz]=8
    return np.minimum(kfree,8)

def toggle_tensor(a):
    y,z=divmod(int(a),16)
    s=np.array([int((z&m)==z) for m in range(1,16)],np.uint8)
    E=np.zeros((76,15),np.uint8)
    if y==0:E[:]=s
    else:E[y-1]=s
    return E

def score_rank(T):
    return [gb.rank_cols(gb.pack_matrix(T[:,:,q])) for q in range(40)]

def main():
    ap=__import__('argparse').ArgumentParser()
    ap.add_argument('--aref',type=float,default=.02)
    ap.add_argument('--restarts',type=int,default=12)
    ap.add_argument('--steps',type=int,default=50000)
    args=ap.parse_args();t0=time.monotonic()
    src=np.load(SRC);words=np.asarray(src['angle_words'],np.uint8);edges=np.asarray(src['tree_edges'],np.int64)
    kfree=amplitude_free_counts(words,edges,args.aref)
    allowed=np.stack([kfree>bit for bit in range(8)],axis=2)
    moves=[(int(a),int(t),int(b)) for a,t,b in zip(*np.nonzero(allowed))]
    assert len(moves)/words.size/8 <= .05, (len(moves),words.size*8)
    # Mixed tensor for each loader; test the one-cell delta formula once.
    initial=[ls.tensor_mod_free(gc.delta_bits(words,k)) for k in range(15)]
    Ecache=[toggle_tensor(a) for a in range(ls.L)]
    aa,tt,bb=moves[len(moves)//2];kk=tt//5;qq=(tt%5)*8+bb
    wtest=words.copy();wtest[aa,tt]^=1<<bb
    test=ls.tensor_mod_free(gc.delta_bits(wtest,kk))
    assert np.array_equal(test,initial[kk] ^ np.eye(40,dtype=np.uint8)[qq][None,None,:]*Ecache[aa][:,:,None])

    # Keep a mutable word table and exact mixed tensors. Each angle-bit flip
    # toggles output bit q in loader k and loader k+1 (if it exists).
    T0=[x.copy() for x in initial]
    R0=[score_rank(x) for x in T0]
    base_score=sum(sum((r+1)//2 for r in row) for row in R0)
    state={'words':words.copy(),'T':[x.copy() for x in T0],
           'ranks':[r.copy() for r in R0], 'score':base_score}
    def apply(move,sign=1):
        a,t,b=move;k=t//5;q=(t%5)*8+b;E=Ecache[a]
        state['words'][a,t]^=1<<b
        for loader in (k,k+1):
            if loader>=15:continue
            old=state['ranks'][loader][q]
            state['T'][loader][:,:,q]^=E
            new=gb.rank_cols(gb.pack_matrix(state['T'][loader][:,:,q]))
            state['ranks'][loader][q]=new
            state['score'] += ((new+1)//2)-((old+1)//2)
    # Exhaustive one-toggle marginal screen.
    hist={};best_move=None;best_delta=0
    for move in moves:
        a,t,b=move;k=t//5;q=(t%5)*8+b;E=Ecache[a];d=0
        for loader in (k,k+1):
            if loader>=15:continue
            old=R0[loader][q]
            new=gb.rank_cols(gb.pack_matrix(T0[loader][:,:,q]^E))
            d+=((new+1)//2)-((old+1)//2)
        hist[d]=hist.get(d,0)+1
        if d<best_delta:best_delta=d;best_move=move
    best_state={'score':base_score,'words':words.copy()};runs=[]
    for restart in range(args.restarts):
        state={'words':words.copy(),'T':[x.copy() for x in T0],
               'ranks':[r.copy() for r in R0], 'score':base_score}
        rng=random.Random(20261108+restart*1009)
        if restart:
            # Seed later starts by a random valid masked completion.
            for _ in range(restart*20):apply(rng.choice(moves))
        cur=state['score'];local=cur;local_words=state['words'].copy();accepted=0
        for step in range(args.steps):
            move=rng.choice(moves);before=state['score'];apply(move)
            cand=state['score'];d=cand-before
            temp=1.5*(1-step/args.steps)+.08
            if d<=0 or rng.random()<math.exp(-d/temp):
                cur=cand;accepted+=1
                if cur<local:local=cur;local_words=state['words'].copy()
            else:apply(move)
            if local<best_state['score']:
                best_state={'score':local,'words':local_words.copy()}
        runs.append({'restart':restart,'best_score':local,'accepted_moves':accepted,
                     'moves':args.steps,'changed_bits':int(np.count_nonzero(local_words!=words))})
        print('restart',restart,'best',local,'global',best_state['score'],'accepted',accepted,flush=True)
    best=best_state['words'];diff=words^best;changed=[(int(a),int(t),int(b)) for a,t,b in zip(*np.nonzero(diff[:,:,None] & (1<<np.arange(8,dtype=np.uint8))))] if False else None
    # Explicit bit-level changed-coordinate list and strict mask check.
    changes=[]
    for a,t in zip(*np.nonzero(diff)):
        x=int(diff[a,t])
        for b in range(8):
            if (x>>b)&1:changes.append((int(a),int(t),b))
    assert all((kfree[a,t]>b) for a,t,b in changes)
    finalT=[ls.tensor_mod_free(gc.delta_bits(best,k)) for k in range(15)]
    final_score=sum(sum((r+1)//2 for r in score_rank(x)) for x in finalT)
    assert final_score==best_state['score']
    # Every individual changed bit is below the declared amplitude threshold.
    wordpath=OUT/f'words_aref_{args.aref:g}.npz';OUT.mkdir(parents=True,exist_ok=True)
    np.savez(wordpath,angle_words=best,tree_edges=edges)
    result={'method':'global bitwise completion under amplitude masks; exact per-output mixed rank objective',
            'parameters':vars(args),'angle_word_sha256':gc.arr_sha(best),
            'AREF':args.aref,'free_bit_cells':len(moves),'free_fraction_of_all_angle_bits':len(moves)/(words.size*8),
            'baseline_rank_product_price':base_score,'best_rank_product_price':best_state['score'],
            'rank_price_delta':best_state['score']-base_score,'changed_bit_count':len(changes),
            'changed_bit_fraction_of_all_angle_bits':len(changes)/(words.size*8),
            'single_move_delta_histogram':{str(k):v for k,v in sorted(hist.items())},
            'best_single_move_delta':best_delta,'best_single_move':best_move,
            'final_exact_recomputed_rank_price':final_score,'word_npz':str(wordpath),
            'restart_histories':runs,'elapsed_s':time.monotonic()-t0}
    (OUT/f'search_aref_{args.aref:g}.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ('AREF','free_fraction_of_all_angle_bits','baseline_rank_product_price','best_rank_product_price','rank_price_delta','changed_bit_count','changed_bit_fraction_of_all_angle_bits','elapsed_s')},indent=2))
if __name__=='__main__':main()
