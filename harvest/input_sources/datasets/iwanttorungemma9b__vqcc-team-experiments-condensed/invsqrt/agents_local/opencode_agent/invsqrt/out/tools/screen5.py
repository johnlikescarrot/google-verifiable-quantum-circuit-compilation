"""screen5.py — per-exponent-class precision (prompt item 5).

Two independent levers, both verified by the exact uint64 evaluator:
  A. class-dropped ROWS: row j (coordinate bit j of d) is skipped entirely for
     exponent class e when j < db[e].  Circuit meaning: the class flag masks the
     row's adder column for that class.  Saves outer rows for weak classes.
  B. per-row TRUNCATION: val_j words are cut below absolute Y-bit position c_j
     (i.e. val_j -> (val_j >> c_j) << c_j).  In circuit this deletes the bottom
     c_j width-bits of every row word.  A bit of val_j at position b contributes
     2^(b + 64 - F1 + s) theta units for class e, so it is droppable when that is
     far below tol_e.  Search is exact (global eval after each candidate cut).

Also emits data-driven feature stats for the ledger:
  - per class e: s, Y_tol (units of Y), Y span, needed Y-bit range
  - rotation union: |{ Y bit-positions needed by >=1 class }|  (Y is class-
    invariant scale, so positions are directly comparable across classes)
  - per row j: active classes, final cut c_j, word width w_j (width units for
    the outer stage), and total outer width budget SUM_j w_j.

CLI:
  python screen5.py [--baddr 7 --F1 38 --I0 2 --dr-slope 0 --dr-curv 0
                     --row-frac 0.125 --budget 0.99 --bbudget 0.95 --json PATH]
"""
from __future__ import annotations
import sys, json, time, argparse
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from screen_quad import Dom, run_config
from screen_trim import trim_words


def eval_with_cuts(dom, leaf, d, W, R, Kq, nleaf, k, I0, drop_bottom, Woff,
                   base_shift, cuts=None, class_db=None, idx=None):
    """Exact eval; cuts[j] = absolute Y-bit position below which val_j is cut;
    class_db[e] = number of bottom rows skipped for exponent class e;
    idx = optional subset of x (leaf, d, Woff, and dom arrays are subset too)."""
    if idx is not None:
        leaf, d = leaf[idx], d[idx]
        s_arr = dom.s[idx].astype(np.uint64)
        tgt, tol = dom.target[idx], dom.tol[idx]
        e_arr = dom.e[idx].astype(np.int64)
    else:
        s_arr = dom.s.astype(np.uint64)
        tgt, tol = dom.target, dom.tol
        e_arr = dom.e.astype(np.int64)
    if Kq is not None:
        I = np.arange(I0, k)
        inc = np.round(Kq[:, None] * (2.0 ** (I[None, :] - (k - 1)))).astype(np.int64)
        bits = ((d[:, None] >> I[None, :]) & 1)
        Rv = R[leaf] - (bits * inc[leaf]).sum(axis=1)
    else:
        Rv = R[leaf].astype(np.int64)
    Y = W[leaf].astype(np.int64) + Woff[leaf]
    db_arr = None if class_db is None else np.asarray(
        [class_db.get(int(e_), 0) for e_ in e_arr])
    for j in range(k):
        if j < drop_bottom:
            continue
        val = (Rv * np.int64(1 << j) + np.int64(1 << (k - 1))) >> k
        c = 0 if cuts is None else int(cuts[j])
        if c > 0:
            val = (val >> c) << c
        bit = (d >> j) & 1
        if db_arr is not None:
            bit = np.where(db_arr > j, 0, bit)
        if np.any(bit):
            Y -= bit * val
    theta = (Y.astype(np.uint64) << base_shift) << s_arr
    err = (theta - tgt).view(np.int64)
    used = np.abs(err).astype(np.uint64)
    ratio = used / tol
    return Y, used, ratio


def class_groups(dom):
    e = dom.e.astype(np.int64)
    cls = np.unique(e)
    return [(int(ev), np.nonzero(e == ev)[0]) for ev in cls]


def screen_class(tag="cd5", Baddr=7, F1=38, dr_slope=0, dr_curv=0, I0=2,
                 retune_w=8, r_trim=2, k_trim=1, row_frac=0.125, budget=0.99,
                 bbudget=0.95, verbose=True):
    """Returns (res_dict, ctx_dict)."""
    t0 = time.time()
    dom = Dom()
    res0, ctx = run_config(Baddr=Baddr, F1=F1, dr_slope=dr_slope, dr_curv=dr_curv,
                           I0=I0, drop_bottom=0, retune_w=retune_w, verbose=False)
    if ctx is None:
        return dict(tag=tag, fail=True, **res0), None
    leaf, d, k, nleaf = ctx['leaf'], ctx['d'], ctx['k'], ctx['nleaf']
    W, R, Kq, Woff = ctx['W'], ctx['R'].copy(), ctx['Kq'].copy(), ctx['Woff']
    base_shift = np.uint64(64 - F1)

    # trims (exact-objective, done at full rows; re-verified after cuts)
    R, Kq, ratio0, used0 = trim_words(dom, leaf, d, W, R, Kq, nleaf, k, I0, 0,
                                      Woff, base_shift, r_trim=r_trim,
                                      k_trim=k_trim)
    Y0, used0, ratio0 = eval_with_cuts(dom, leaf, d, W, R, Kq, nleaf, k, I0, 0,
                                       Woff, base_shift)
    base_max = float(ratio0.max())

    # ---------- A: per-class row drops ----------
    groups = class_groups(dom)
    db = {}
    per_class = []
    for ev, idx in groups:
        s_e = int(dom.s[idx[0]])
        tol_y = int(dom.tol[idx].min()) >> (64 - F1 + s_e)  # exact, conservative
        rr0 = float((used0[idx] / dom.tol[idx]).max())
        got = 0
        for cand in (1, 2, 3, 4):
            _, _, rc = eval_with_cuts(dom, leaf, d, W, R, Kq, nleaf, k,
                                      I0, cand, Woff, base_shift, idx=idx)
            if float(rc.max()) <= bbudget:
                got = cand
            else:
                break
        db[ev] = got
        per_class.append(dict(e=ev, s=s_e, tol_y=tol_y, drop=got, ratio0=rr0,
                              db_bits=got))
    # ---------- B: per-row truncation search (exact global evals) ----------
    cuts = [0] * k
    # upper bound per row from class tolerances
    ub = []
    for j in range(k):
        lim = None
        for ev, idx in groups:
            if j < db[ev]:
                continue
            s_e = int(dom.s[idx[0]])
            tol_y = int(dom.tol[idx].min()) >> (64 - F1 + s_e)
            c_e = int(np.floor(np.log2(float(tol_y) * row_frac)))
            lim = c_e if lim is None else min(lim, c_e)
        ub.append(max(lim, 0) if lim is not None else 0)
    Ymin_c = Y0.copy()
    rowtab = []
    for j in range(k):
        row_lo, row_hi = 0, ub[j]
        best_c = 0
        while row_lo <= row_hi:  # binary search largest feasible cut
            mid = (row_lo + row_hi) // 2
            cuts_try = cuts[:j] + [mid] + [0] * (k - j - 1)
            _, _, rr = eval_with_cuts(dom, leaf, d, W, R, Kq, nleaf, k, I0, 0,
                                      Woff, base_shift, cuts=cuts_try,
                                      class_db=db)
            if float(rr.max()) <= budget:
                best_c = mid
                row_lo = mid + 1
            else:
                row_hi = mid - 1
        cuts[j] = best_c
    Yf, usedf, ratiof = eval_with_cuts(dom, leaf, d, W, R, Kq, nleaf, k, I0, 0,
                                       Woff, base_shift, cuts=cuts, class_db=db)
    final_max = float(ratiof.max())
    final_margin = int((dom.tol - usedf).min())

    # ---------- feature stats ----------
    # per-row word widths with cuts (data-driven)
    Rvx = None  # reconstruct Rv per x once (same formula as eval_with_cuts)
    I = np.arange(I0, k)
    incs = np.round(Kq[:, None] * (2.0 ** (I[None, :] - (k - 1)))).astype(np.int64)
    bts = ((d[:, None] >> I[None, :]) & 1)
    Rvx = R[leaf] - (bts * incs[leaf]).sum(axis=1)
    del bts, incs
    rowtab = []
    total_width = 0
    base_width_total = 0
    for j in range(k):
        val = (Rvx * np.int64(1 << j) + np.int64(1 << (k - 1))) >> k
        amax = int(np.abs(val).max())
        w_full = int(amax).bit_length() + 1
        c_j = cuts[j]
        w_j = max(w_full - c_j, 0)
        act = sum(1 for ev, _ in groups if j >= db[ev])
        total_width += w_j
        base_width_total += w_full
        rowtab.append(dict(j=j, c=c_j, w=w_j, w_full=w_full, n_active_classes=act,
                           val_amax=amax))
    # rotation union: per class needed Y-bit range
    union = set()
    per_class2 = []
    for pc, (ev, idx) in zip(per_class, groups):
        s_e = pc['s']
        Ymaxs = int(np.abs(Yf[idx]).max())
        tol_y = pc['tol_y']
        b_hi = max(int(Ymaxs).bit_length(), 1)
        b_lo = max(int(np.floor(np.log2(float(tol_y) * 0.25))) - 0, 0)
        pos = set(range(b_lo, b_hi + 1))
        union |= pos
        per_class2.append({**pc, 'b_lo': b_lo, 'b_hi': b_hi, 'n_ybits': len(pos)})
    n_rot_est = len(union)

    out = dict(tag=tag, Baddr=Baddr, F1=F1, dr_slope=dr_slope, dr_curv=dr_curv,
               I0=I0, base_max_ratio=base_max, final_max_ratio=final_max,
               final_min_margin_units=final_margin,
               per_class_drops={str(e_): v_ for e_, v_ in db.items()},
               per_class=per_class2, cuts=cuts, rowtab=rowtab,
               total_outer_width=total_width, base_outer_width=base_width_total,
               n_rot_union=n_rot_est, budget=budget, bbudget=bbudget,
               row_frac=row_frac, seconds=round(time.time() - t0, 2))
    out['per_class'] = per_class2
    if verbose:
        keep = {kk: out[kk] for kk in
                ('tag', 'base_max_ratio', 'final_max_ratio',
                 'final_min_margin_units', 'total_outer_width',
                 'base_outer_width', 'n_rot_union', 'per_class_drops', 'seconds')}
        print(json.dumps(keep))
    return out, dict(leaf=leaf, d=d, W=W, R=R, Kq=Kq, Woff=Woff, k=k, nleaf=nleaf)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baddr", type=int, default=7)
    ap.add_argument("--F1", type=int, default=38)
    ap.add_argument("--I0", type=int, default=2)
    ap.add_argument("--dr-slope", type=int, default=0)
    ap.add_argument("--dr-curv", type=int, default=0)
    ap.add_argument("--row-frac", type=float, default=0.125)
    ap.add_argument("--budget", type=float, default=0.99)
    ap.add_argument("--bbudget", type=float, default=0.95)
    ap.add_argument("--json", type=str, default="")
    a = ap.parse_args()
    tag = f"cd5_B{a.baddr}_F{a.F1}_I{a.I0}_ds{a.dr_slope}_dc{a.dr_curv}"
    out, _ = screen_class(tag=tag, Baddr=a.baddr, F1=a.F1, dr_slope=a.dr_slope,
                          dr_curv=a.dr_curv, I0=a.I0, row_frac=a.row_frac,
                          budget=a.budget, bbudget=a.bbudget)
    if a.json:
        Path(a.json).write_text(json.dumps(out, default=float, indent=1))
        print("->", a.json)


if __name__ == "__main__":
    main()
