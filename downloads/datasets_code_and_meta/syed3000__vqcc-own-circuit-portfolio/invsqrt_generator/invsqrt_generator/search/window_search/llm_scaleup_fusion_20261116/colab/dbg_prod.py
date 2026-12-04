import sys; sys.path.insert(0,'/content/work/src')
import prod_reuse as PR, ccz_merge as CM
from kmscan import parse_kmx
from xmsim import polys_equal
ops=parse_kmx('/content/work/circuit/row25.kmx'); fr=CM.frames(ops)
i=19910; g=19897
print(ops[i].line, ops[g].line, fr[i]==fr[g+1], fr[i], fr[g+1])
for k in range(g, i+1): print(k+1, ops[k].line, fr[k]==fr[i])
sim,nb=PR.new_sim(ops)
for k,op in enumerate(ops):
    if k==g+1:
        st_q36=dict(sim.q[36])
    if k==i:
        K=sim.cond(op); A,Bq,C=(sim.q[x] for x in op.qs)
        P=sim.mul(K, sim.mul(A,C))
        print('P terms', len(P), 'K terms', len(K))
        Kt=sim.mul(K, st_q36)
        print('equal', polys_equal(Kt,P,sim.valid), 'Kt terms', len(Kt), sorted(Kt.keys())[:5], sorted(P.keys())[:5])
        break
    sim.step(op)
