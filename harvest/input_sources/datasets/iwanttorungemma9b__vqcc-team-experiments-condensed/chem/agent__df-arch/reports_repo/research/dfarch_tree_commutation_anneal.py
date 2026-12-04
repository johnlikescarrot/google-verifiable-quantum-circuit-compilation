#!/usr/bin/env python3
"""Search longer exact Givens commutations using a per-output rank surrogate.

Two adjacent records may be exchanged only when their tree edges are
vertex-disjoint; the angle word columns move with the edges. The surrogate
sum_j,b ceil(rank(M[j,b])/2) is evaluated exactly from each paired angle
function's (76 x 15) mixed y/z matrix. This is a search heuristic, not the
official loader Toffoli count.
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
OUT=ROOT/'out/research/dfarch_tree_commutation_anneal'

def main():
    ap=__import__('argparse').ArgumentParser()
    ap.add_argument('--restarts',type=int,default=32)
    ap.add_argument('--steps',type=int,default=100000)
    args=ap.parse_args(); t0=time.monotonic()
    src=np.load(SRC); words=np.asarray(src['angle_words'],np.uint8); edges=np.asarray(src['tree_edges'],np.int64)
    # Feature[t][b] is the mixed tensor for angle bit b at tree-edge index t.
    feat=[]
    for t in range(75):
        row=[]
        for b in range(8):
            bit=((words[:,t]>>b)&1).astype(np.uint8)[:,None]
            row.append(ls.tensor_mod_free(bit)[:,:,0])
        feat.append(row)
    # One pair cost covers all 8 bits of a single angle pair.
    pair=np.zeros((76,76),np.int16)
    ranks=np.zeros((76,76,8),np.uint8)
    for u in range(75):
        for v in range(76):
            if v==75: # zero/absent previous angle
                mats=feat[u]
            else:
                mats=[feat[u][b]^feat[v][b] for b in range(8)]
            rr=[gb.rank_cols(gb.pack_matrix(M)) for M in mats]
            ranks[u,v]=rr
            pair[u,v]=sum((r+1)//2 for r in rr)
    def score(p):
        s=0
        for k in range(15):
            for j in range(5):
                u=p[5*k+j]
                if k==0:s+=pair[u,75]
                else:s+=pair[u,p[5*(k-1)+j]]
        return int(s)
    base=list(range(75)); baseline=score(base)
    legal_initial=[i for i in range(74) if not set(map(int,edges[i])) & set(map(int,edges[i+1]))]
    assert legal_initial
    rng0=random.Random(20261108); best_score=baseline; best_p=base.copy(); histories=[]
    for restart in range(args.restarts):
        p=base.copy(); rng=random.Random(20261108+restart*7919)
        # Later restarts begin with a legal random walk from the source.
        if restart:
            for _ in range(restart*4):
                i=rng.randrange(74)
                if set(map(int,edges[p[i]])) & set(map(int,edges[p[i+1]])):
                    continue
                p[i],p[i+1]=p[i+1],p[i]
        cur=score(p); local=cur; local_p=p.copy(); accepted=0
        for step in range(args.steps):
            i=rng.randrange(74)
            if set(map(int,edges[p[i]])) & set(map(int,edges[p[i+1]])):
                continue
            p[i],p[i+1]=p[i+1],p[i]
            cand=score(p); temp=0.8*(1-step/args.steps)+0.08
            d=cand-cur
            if d<=0 or rng.random()<math.exp(-d/temp):
                cur=cand; accepted+=1
                if cur<local: local=cur; local_p=p.copy()
            else:p[i],p[i+1]=p[i+1],p[i]
            if local<best_score: best_score=local;best_p=local_p.copy()
        histories.append({'restart':restart,'best_score':local,'accepted_moves':accepted,
                          'moves':args.steps,'best_schedule':local_p})
        print('restart',restart,'best',local,'global',best_score,'accepted',accepted,flush=True)
    # Validate the best schedule by decoding every word vector at fp64; the
    # exact rotations commute, while the measured discrepancy is roundoff.
    def decode(w,e):
        v=np.zeros((len(w),76),np.float64);v[:,0]=1.
        for q,(a,c) in enumerate(e):
            th=np.pi*w[:,q].astype(np.float64)/128.
            x,y=v[:,a].copy(),v[:,c].copy()
            v[:,a]=np.cos(th)*x-np.sin(th)*y
            v[:,c]=np.sin(th)*x+np.cos(th)*y
        return v
    newwords=words[:,best_p]; newedges=edges[best_p]
    vec0=decode(words,edges);vec1=decode(newwords,newedges)
    absdiff=np.abs(vec0-vec1)
    # All scheduled adjacencies in the path preserve order of overlapping
    # operations; replaying an adjacent-swap insertion path gives a certificate.
    p=list(range(75)); proof_swaps=[]
    for dst,item in enumerate(best_p):
        pos=p.index(item)
        while pos>dst:
            assert not (set(map(int,edges[p[pos-1]])) & set(map(int,edges[p[pos]])))
            proof_swaps.append([pos-1,pos]);p[pos-1],p[pos]=p[pos],p[pos-1];pos-=1
    assert p==best_p
    meta={'method':'simulated annealing of exact pair-rank surrogate over adjacent disjoint-edge commutations',
          'parameters':vars(args),'baseline_surrogate':baseline,'best_surrogate':best_score,
          'surrogate_delta':best_score-baseline,'legal_adjacent_swap_positions_at_start':legal_initial,
          'best_schedule':best_p,'adjacent_swap_certificate':proof_swaps,
          'tree_edges_sha256':gc.arr_sha(newedges),'angle_words_sha256':gc.arr_sha(newwords),
          'decoded_vector_max_abs_difference':float(absdiff.max()),
          'decoded_vector_max_l2_difference':float(np.linalg.norm(vec0-vec1,axis=1).max()),
          'restart_histories':histories,'elapsed_s':time.monotonic()-t0}
    OUT.mkdir(parents=True,exist_ok=True)
    np.savez(OUT/'best_schedule.npz',angle_words=newwords,tree_edges=newedges,permutation=np.asarray(best_p,np.int64))
    (OUT/'search.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(json.dumps({k:meta[k] for k in ('baseline_surrogate','best_surrogate','surrogate_delta','decoded_vector_max_abs_difference','decoded_vector_max_l2_difference','elapsed_s')},indent=2))
if __name__=='__main__': main()
