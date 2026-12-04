"""Unconstrained iterated 1-opt descent at C=43 (no loader-cost limit): how far can ANY sequence of single-word
±1 moves (two-body rows) + exact w re-optimisation (BCD) push min error_2?  Exact model throughout.

usage: descent.py [C] [rounds] [rows_per_round] [batches e.g. 1-14]
"""
from moves import *

C = int(sys.argv[1]) if len(sys.argv) > 1 else 43
rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 30
per = int(sys.argv[3]) if len(sys.argv) > 3 else 200
bspec = sys.argv[4] if len(sys.argv) > 4 else '0-14'
b0, b1 = map(int, bspec.split('-'))
angles = list(range(5 * b0, 5 * b1 + 5))
tag = f'C{C}_b{bspec}'
pub = load_pub()
words0 = pub['angle_words'].astype(np.int64); te = pub['tree_edges']
words = words0.copy()
Tp = get_Tp()
U2 = decode(words, te, 8)[76:].copy()
model = E2Model(U2, Tp)
w = np.load(os.path.join(SCR, f'w_bcd_C{C}_lbfgs.npy'))
e2, w = bcd_min(model, w, sweeps=50)
print(f'start e2={e2:.7f}', flush=True)
t0 = time.time()
cc = candidates(words, range(1144), [-1, 1], angles)
u1 = cand_vectors(words, te, cc)
cache = os.path.join(SCR, 'dTd_pub_-1_1.npy')
if bspec == '0-14' and os.path.exists(cache) and len(np.load(cache)) == len(cc):
    dTd = np.load(cache)
else:
    dTd = dTd_batch(model.U2, u1, cc[:, 0], Tp)
print('init', round(time.time() - t0), 's', flush=True)
hist = []
per_cur = per
for rnd in range(rounds):
    scr = Screener(model, w)
    dE, _ = scr.delta(cc[:, 0], u1, dTd)
    o = np.argsort(dE)
    chosen = {}
    for j in o:
        if dE[j] >= 0 or len(chosen) >= per:
            break
        i = int(cc[j, 0])
        if i not in chosen:
            chosen[i] = j
    if not chosen:
        print('no improving move'); break
    base = model.e2sq(w)
    items = sorted(chosen.items(), key=lambda kv: dE[kv[1]])
    m_try = min(per_cur, len(items))
    while True:
        sel_items = items[:m_try]
        saved = [(i, model.U2[i].copy(), words[76 + i].copy()) for i, _ in sel_items]
        for i, j in sel_items:
            _, t, d = cc[j]
            g_, s_ = gauge_split(words[76 + i:77 + i])
            s2 = s_[0, t] + d
            words[76 + i, t] = (s2 % 256) ^ (g_[0, t] << 7)
            model.set_row(i, u1[j])
        now = model.e2sq(w)
        if now < base or m_try == 1:
            break
        for i, uo, wo in reversed(saved):
            model.set_row(i, uo); words[76 + i] = wo
        m_try = max(1, m_try // 2)
    if now >= base:
        print('single best move does not improve exactly; stop'); break
    per_cur = min(per, m_try * 2) if m_try == min(per_cur, len(items)) else m_try
    chosen = dict(sel_items)
    pred = sum(dE[j] for j in chosen.values())
    e2_fix = math.sqrt(now)
    e2, w = bcd_min(model, w, sweeps=30)
    # refresh candidates of changed rows
    rows = np.array(sorted(chosen))
    keep = ~np.isin(cc[:, 0], rows)
    ncc = candidates(words, rows, [-1, 1], angles)
    nu1 = cand_vectors(words, te, ncc)
    ndT = dTd_batch(model.U2, nu1, ncc[:, 0], Tp)
    cc = np.concatenate([cc[keep], ncc]); u1 = np.concatenate([u1[keep], nu1]); dTd = np.concatenate([dTd[keep], ndT])
    nchg = int((words != words0).sum())
    bychg = [(int((words[:, 5*k:5*k+5] != words0[:, 5*k:5*k+5]).sum())) for k in range(15)]
    hist.append(dict(round=rnd, moves=len(chosen), pred=float(pred), e2_fixed_w=e2_fix, e2=e2, changed_words=nchg))
    print(f'round {rnd}: {len(chosen)} moves pred dE {pred:.2e}  e2(fixed w) {e2_fix:.7f}  e2(BCD) {e2:.7f}  '
          f'changed words {nchg}  t={time.time()-t0:.0f}s  by batch {bychg}', flush=True)
    np.savez(os.path.join(SCR, f'descent_{tag}.npz'), words=words, w=w, hist=json.dumps(hist))
print(json.dumps(hist[-1] if hist else {}))
