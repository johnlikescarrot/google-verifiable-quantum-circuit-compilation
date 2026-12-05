"""Sweep (R,B,C,brot,J) through the VERIFIER's own cost model (read-only import).
Maps every cliff/discontinuity and ranks neighbor shapes by heuristic T*Q.
Angles part held fixed (4359 fwd); Q angles_temp=77, sel=11 assumed (recomputed where L changes sel).
"""
import sys
sys.path.insert(0, '/workspaces/Quantum1/data/verifiers/dfthcsos')
from scoreinfra.costs_prepare import SpinFreeData_V1

N = 76; CHI = 10
A_FWD = 4359  # incumbent forward angles Toffolis (will note per-shape caveat)

def heur(R, B, C, brot):
    m = SpinFreeData_V1(R=R, B=B, C=C, N=N, chi=CHI, beta=brot)
    o = m.outer_state_prep(); i = m.inner_state_prep(); g = m.givens_rotations()
    oq = m.outer_state_prep_qubit_cost(); iq = m.inner_state_prep_qubit_cost()
    return dict(outer=o, inner=i, givens=g, T=o + i + g,
                op=oq['persistent'], ot=oq['temporary'],
                ip=iq['persistent'], it=iq['temporary'])

def full(R, B, C, brot, J):
    h = heur(R, B, C, brot)
    L = N + R * B
    sel = (L - 1).bit_length()
    words = J * brot
    # angles workspace upper bound under 128 cap:
    aws_max = 128 - sel - words
    pers = h['op'] + h['ip'] + words
    temp = max(h['ot'], h['it'], 77)  # incumbent angles_temp=77; flag if aws changes it
    T = 2 * A_FWD + h['T']
    Q = pers + temp
    return dict(L=L, sel=sel, aws_max=aws_max, Tall=T, Q=Q, TxQ=T * Q, **h)

base = full(8, 143, 45, 8, 5)
print('base (8,143,45,b8,J5):', base)
print()
print('--- R sweep (B=143,C=45) ---')
for R in [6, 7, 8, 9]:
    try:
        f = full(R, 143, 45, 8, 5)
        dT = f['Tall'] - base['Tall']
        print(f"R={R}: L={f['L']} T={f['Tall']} ({dT:+d},{100*dT/base['Tall']:+.2f}%) Q={f['Q']} (it={f['it']},ip={f['ip']},op={f['op']}) TxQ ratio={f['TxQ']/base['TxQ']:.4f}")
    except ValueError as e:
        print(f'R={R}: ValueError {e}')
print()
print('--- C sweep (R=8,B=143) ---')
for C in [43, 44, 45, 46, 47]:
    f = full(8, 143, C, 8, 5)
    dT = f['Tall'] - base['Tall']
    print(f"C={C}: T={f['Tall']} ({dT:+d},{100*dT/base['Tall']:+.2f}%) Q={f['Q']} (it={f['it']}) TxQ ratio={f['TxQ']/base['TxQ']:.4f}")
print()
print('--- B sweep (R=8,C=45), watch k2 cliff ---')
import math
for B in [120, 127, 128, 129, 130, 140, 143, 144, 150, 200, 255, 256, 257, 286]:
    try:
        m = SpinFreeData_V1(R=8, B=B, C=45, N=N, chi=CHI, beta=8)
        # recover k2 actually used: replicate inner logic? just report costs
        f = full(8, B, 45, 8, 5)
        dT = f['Tall'] - base['Tall']
        print(f"B={B}: L={f['L']} sel={f['sel']} T={f['Tall']} ({dT:+d}) Q={f['Q']} (it={f['it']},ip={f['ip']}) ratio={f['TxQ']/base['TxQ']:.4f}")
    except ValueError as e:
        print(f'B={B}: ValueError {e}')
print()
print('--- R=7 combos ---')
for (R, B, C) in [(7, 143, 45), (7, 143, 44), (7, 129, 45), (7, 129, 44), (7, 128, 45), (6, 143, 45)]:
    try:
        f = full(R, B, C, 8, 5)
        dT = f['Tall'] - base['Tall']
        print(f"R={R},B={B},C={C}: L={f['L']} sel={f['sel']} T={f['Tall']} ({dT:+d},{100*dT/base['Tall']:+.2f}%) Q={f['Q']} (it={f['it']}) ratio={f['TxQ']/base['TxQ']:.4f}")
    except ValueError as e:
        print(f'R={R},B={B},C={C}: ValueError {e}')
print()
print('--- brot sweep (8,143,45,J=5; angles fixed assumption INVALID here, heuristic+givens only) ---')
for brot in [7, 8, 9, 10]:
    h = heur(8, 143, 45, brot)
    print(f"brot={brot}: givens={h['givens']} inner={h['inner']} it={h['it']} words_persist={5*brot}")
print()
print('--- J sweep Q-side exact (infra fwd = 80*K, K=ceil(75/J)) ---')
for J in [3, 4, 5, 6, 8, 15]:
    K = -(-75 // J)
    print(f"J={J}: K={K} infra_fwd={80*K} words_persist={J*8} aws_max={128-11-J*8}")
