"""Port the arXiv:2610.22367 Reed-Solomon DQI circuit (github.com/andigu/uncompute, Apache-2.0, tasks/dqi-reed-solomon/
circuits/discovered) to the competition's dqi task, by exact text edits on a copy (circuits/dynmask/circuit.py):

1. Per-shot masks.  The paper bakes one public mask c into the circuit; the competition draws masks M_j per shot into
   classical registers E0..E4094.  The mask enters only through lambda_j (one field element per position) and the
   pairing row masks r_a(lambda_j), both GF(2)-linear in the mask bits.  So every mask-gated CX of the pairing becomes
   a fixed list of CXs each conditioned (when=) on one mask bit; kickmix bills a bit-conditioned CX at 0 Toffolis.
   The single-unit-vector shortcut is dropped (sA is always built), so the pairing Toffolis per point are unchanged.
2. No interpolation.  The fixed-mask Vandermonde step (zlin + the 71 killed points) needs c at build time; it is
   removed and every point is live (+71 sweep points).  zlin and the killed points cancel exactly, so the phase is
   sum_j Tr(lambda_j e_j) either way.
3. Field map.  The paper's field is GF(2)[x]/4331 with gamma = 2; the competition's is GF(2)[x]/4179 with alpha = 2.
   phi(alpha) = gamma^u is a root of 4179 in the paper field; phi is applied in place to every syndrome word at the
   start and undone at the end (CX networks).  Comp position j becomes paper position u*j mod 4095, and the mask
   transforms by phi^-T, folded into NU[k] below.
4. The cost pin (assert_metrics against meta.json) is replaced by reporting the counts.
    .venv/bin/python src/dqi_port/make_dyn.py      # writes external/uncompute/tasks/dqi-reed-solomon/circuits/dynmask/
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASK = ROOT / 'external/uncompute/tasks/dqi-reed-solomon/circuits'
SRC, DST = TASK / 'discovered', TASK / 'dynmask'

COMP_POLY = 4179          # km.GF2Field(12).modulus in the competition's kickmix

PRELUDE = '''
# ===== dynmask port (src/dqi_port/make_dyn.py) =====================================================
COMP_POLY = %d


def _cmul(a, b2):
    r = 0
    while b2:
        if b2 & 1: r ^= a
        b2 >>= 1; a <<= 1
        if a >> B: a ^= COMP_POLY
    return r


# phi: comp field -> paper field, phi(alpha^k) = R_PHI^k with R_PHI a root of COMP_POLY in the paper field
def _is_root(r):
    acc, p = 0, 1
    for k in range(B + 1):
        if (COMP_POLY >> k) & 1: acc ^= p
        p = gmul(p, r)
    return acc == 0
U_PHI = next(u for u in range(1, M) if _is_root(EXP[u]))
R_PHI = EXP[U_PHI]
PHI_COL = [1]
for _k in range(1, B): PHI_COL.append(gmul(PHI_COL[-1], R_PHI))           # phi(x^k) as paper-field ints
PHI_ROWS = [sum(((PHI_COL[k] >> i) & 1) << k for k in range(B)) for i in range(B)]   # rows[i] bit k
PHIINV_ROWS = f2_matinv(PHI_ROWS, B)
# phase bit <M, e_comp> = <M, PhiInv e_paper>: lambda = sum_k M_k NU[k], NU[k] = sum_k' PhiInv[k][k'] MU[k']
NU = []
for _k in range(B):
    _v = 0
    for _kk in range(B):
        if (PHIINV_ROWS[_k] >> _kk) & 1: _v ^= MU[_kk]
    NU.append(_v)
U_INV = pow(U_PHI, -1, M)
T_OF_COMP = [(M - (U_PHI * _j) %% M) %% M for _j in range(M)]            # sweep iteration t of comp position j
# SA_TERMS[a]: the (c, k) with bit c of r_a(NU[k]) set: CX(som[c] -> sA) conditioned on mask bit k
PR_NU = [pair_rows(NU[_k]) for _k in range(B)]
SA_TERMS = [[(c, k) for c in range(B) for k in range(B) if (PR_NU[k][a] >> c) & 1] for a in range(B)]
# ====================================================================================================
''' % COMP_POLY


def edit(s, old, new, count=1):
    assert s.count(old) == count, (s.count(old), old[:80])
    return s.replace(old, new)


def main():
    shutil.rmtree(DST, ignore_errors=True)
    shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns('circuit.ops.xz', 'profile.pdf', 'liveness.json'))
    p = DST / 'circuit.py'; s = p.read_text()
    # prelude after the LIVE table; every point live
    s = edit(s, 'LIVE = np.array([bool(LAMJ2[(M - t) % M]) for t in range(M)])\nassert int(LIVE.sum()) == NLIVE\n',
             'LIVE = np.ones(M, dtype=bool)                                   # dynmask: every point live\n' + PRELUDE)
    # pairing: always build sA from mask-bit-conditioned CXs; drop the single-vector shortcut
    s = edit(s, '''        cases = [(built[a_], lambda s_: s_["sA"])] + [
            (single[a_, c] & LIVE, lambda s_, c=c: s_["som"][c]) for c in range(B)
        ]
        for c in range(B):
            op(m_sa[a_, c], lambda s_, c=c: b.cx(s_["som"][c], s_["sA"]))''',
             '''        cases = [(LIVE, lambda s_: s_["sA"])]
        for c, k in SA_TERMS[a_]:
            op(LIVE, lambda s_, c=c, k=k: b.cx(s_["som"][c], s_["sA"], when=s_["mb"][0] + (s_["it"] * B + k)))''')
    s = edit(s, '''        for c in reversed(range(B)):
            op(m_sa[a_, c], lambda s_, c=c: b.cx(s_["som"][c], s_["sA"]))''',
             '''        for c, k in reversed(SA_TERMS[a_]):
            op(LIVE, lambda s_, c=c, k=k: b.cx(s_["som"][c], s_["sA"], when=s_["mb"][0] + (s_["it"] * B + k)))''')
    # the prow tables are mask-specific; skip them (the asserts on m_eb / m_v stay)
    s = edit(s, '''    prow = np.zeros((B, M), dtype=np.int64)  # r_a(lam) masks
    for t in range(M):
        if LIVE[t]:
            prow[:, t] = pair_rows(LAMJ2[(M - t) % M])
    single = np.stack([prow == (1 << c) for c in range(B)], axis=1)  # [a, c, t]
    built = ~single.any(axis=1) & LIVE  # [a, t]
    m_sa = np.stack([((prow >> c) & 1).astype(bool) & built for c in range(B)], axis=1)  # [a, c, t]
''', '')
    # the loop body needs the iteration index and the mask bits
    s = edit(s, 'def emit_sweep(b, E, A, omw, ebw, abw):', 'def emit_sweep(b, E, A, omw, ebw, abw, mbits):')
    s = edit(s, '        s_ = {"sA": E.sA, "sB": E.sB, "sT": E.sT, "som": A.open("som", B)}',
             '        s_ = {"sA": E.sA, "sB": E.sB, "sT": E.sT, "som": A.open("som", B), "it": it, "mb": mbits}')
    s = edit(s, '        emit_sweep(b, E, A, OMW, EW + OWD, AFIN + BFIN)', '        emit_sweep(b, E, A, OMW, EW + OWD, AFIN + BFIN, MASKB)')
    # mask registers E0..E4094 (bits in sweep-iteration order), right after the syndrome registers; phi on the syndromes
    s = edit(s, '        syn = list(declare_registers(b, [(f"s{r:02d}", B) for r in range(N)]).values())\n',
             '''        syn = list(declare_registers(b, [(f"s{r:02d}", B) for r in range(N)]).values())
        MASKB = b.bits(M * B)                                   # MASKB[B*t + k] = bit k of the mask at comp position j(t)
        for _jc in range(M):
            _t = T_OF_COMP[_jc]
            b.bit_register(MASKB[B * _t:B * _t + B])
''')
    s = edit(s, '''    with b.phase("zlin"):
        for i in range(N):
            for bb in bitlist(ZMASKI[i], B):
                b.z(syn[i][bb])''', '''    with b.phase("zlin"):                                     # dynmask: field map instead of the fixed-mask Z step
        for i in range(N):
            linear_in_place(b, list(syn[i]), PHI_ROWS)''')
    s = edit(s, '''    bm.reverse()

    # ---- 11. cleanup''', '''    bm.reverse()
    with b.phase("unmap"):
        for i in range(N):
            linear_in_place(b, list(syn[i]), PHIINV_ROWS)

    # ---- 11. cleanup''')
    s = edit(s, '    TOF = assert_metrics(b, __file__)', '    TOF = b.phase_summary()["total_emitted_toffoli"]')
    p.write_text(s)
    print('wrote', p)


if __name__ == '__main__':
    main()
