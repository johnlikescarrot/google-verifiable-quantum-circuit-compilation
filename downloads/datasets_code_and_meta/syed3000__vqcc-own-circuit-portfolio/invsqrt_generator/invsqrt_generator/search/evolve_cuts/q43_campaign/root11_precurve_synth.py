"""Minimize the decision tree selecting a permitted curvature for every input cell."""
from functools import lru_cache
import json
import numpy as np

from root11_precurve import HERE, data, product


def tree(table):
    end = len(table)-1
    @lru_cache(None)
    def allowed(fixed, value):
        if fixed == end:
            return int(table[value])
        bit = (end ^ fixed) & -(end ^ fixed)
        return allowed(fixed|bit,value) & allowed(fixed|bit,value|bit)
    @lru_cache(None)
    def build(fixed, value):
        mask = allowed(fixed, value)
        if mask:
            correction = (mask & -mask).bit_length()-1
            return (1, int(correction!=0), correction)
        best = (len(table)+1, len(table)+1, 0)
        for j in range(end.bit_length()):
            flag = 1<<j
            if fixed & flag:
                continue
            a = build(fixed|flag,value)
            b = build(fixed|flag,value|flag)
            candidate = (a[0]+b[0], a[1]+b[1], j)
            if candidate < best:
                best = candidate
        return best
    def get(fixed, value):
        leaves, nonzero, choice = build(fixed,value)
        if leaves == 1:
            return choice
        flag = 1<<choice
        return [choice,get(fixed|flag,value),get(fixed|flag,value|flag)]
    def evaluate(node, value):
        if isinstance(node,int):
            return node
        j,left,right = node
        return evaluate(right if value>>j&1 else left,value)
    circuit = get(0,0)
    chosen = np.array([evaluate(circuit,i) for i in range(end+1)], np.int64)
    assert np.all((table.astype(np.int64)>>chosen)&1)
    res = build(0,0)
    return dict(leaves=res[0], nonzero_leaves=res[1], tree=circuit), chosen


def run():
    C, seed, v, h, z, allowed = data()
    tests=[]
    for cb,hb in [(4,6),(6,4)]:
        masks = np.load(HERE/f'root11_precurve_coefficient_{cb}_{hb}.npz')['masks']
        solution, chosen = tree(masks)
        idx = ((C[v]>>(14-cb))<<hb) | ((h^(h>>10))>>(10-hb))
        d = chosen[idx]
        assert np.all((allowed >> d) & 1)
        raw = product(C[v],seed[v]+2*d,h)
        recovered = product(C[v],seed[v]+2*d,h,raw)
        expected = (seed[v]+2*d)&63 | ((h&2047)<<6)
        invariant = ((((raw>>16)^(raw>>15))&1)==1)
        actual = ((raw+32768)&65535)-32768
        info = dict(coefficient_high_bits=cb,reflected_h_high_bits=hb,**solution,
                    all_normalized_words=len(v), signed_product_translation_failures=int(np.sum(actual!=z+2*d)),
                    inverse_failures=int(np.sum(recovered!=expected)),top_retirement_failures=int(np.sum(~invariant)),
                    outside_phase_constraints=int(np.sum(~(((allowed>>d)&1).astype(bool)))),
                    chosen_correction_range=[int(d.min()),int(d.max())],complete_circuit=False)
        print({k:t for k,t in info.items() if k!='tree'},flush=True)
        np.savez_compressed(HERE/f'root11_precurve_synth_{cb}_{hb}.npz',decisions=chosen)
        tests.append(info)
    (HERE/'root11_precurve_synth.json').write_text(json.dumps(tests,indent=1)+'\n')


if __name__=='__main__':
    run()
