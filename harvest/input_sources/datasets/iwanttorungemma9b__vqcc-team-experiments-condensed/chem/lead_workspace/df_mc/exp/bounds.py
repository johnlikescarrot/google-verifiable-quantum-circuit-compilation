"""Dimension-count estimates (not rigorous lower bounds for a specific tensor; generic-case counting)."""
import math
def lg_fact(n): return math.lgamma(n + 1) / math.log(2)
res = {}
# 2-level rank-2 products with adaptive fan-out: per product 2(76+15)-4 bits (rank<=2 76x15) + 35 (c)
dof = 2 * (76 + 15) - 4 + 35
for name, dim in [('plain k0-3', 76 * 15 * 35), ('coded k4-14', 36350)]:
    t0 = math.ceil(dim / dof)
    t1 = next(t for t in range(1, 400) if dof * t - lg_fact(t) >= dim)
    res[name] = (dim, t0, t1)
    print(f'{name}: tensor bits {dim}; t >= {t0} (no symmetry), >= {t1} (with t! ordering)')
# deep XAG on 11 inputs, 35 outputs, 1220 care points: sum_i 2(11+i) + 35(12+M) >= 35*1220 (ignoring symmetries)
need = 35 * 1220
M = next(M for M in range(1, 400) if sum(2 * (11 + i) for i in range(1, M + 1)) + 35 * (12 + M) >= need)
M2 = next(M for M in range(1, 400) if sum(2 * (11 + i) for i in range(1, M + 1)) + 35 * (12 + M) - lg_fact(M) >= need)
print(f'deep XAG counting: M >= {M} (no symmetry), >= {M2} (with M! gate ordering)')
# family totals at the 2-level bound with infra 69 + 13/14
for zc in (13, 14):
    tot = 4 * (69 + zc + res['plain k0-3'][2]) + 11 * (69 + zc + res['coded k4-14'][2])
    print(f'2-level bound family total (z-cache {zc}): {tot} per pass; vs 4289: {100*(tot/4289-1):.1f} %; vs 4254: {100*(tot/4254-1):.1f} %')
print('-20 % target vs incumbent 4289:', round(0.8 * 4289))
