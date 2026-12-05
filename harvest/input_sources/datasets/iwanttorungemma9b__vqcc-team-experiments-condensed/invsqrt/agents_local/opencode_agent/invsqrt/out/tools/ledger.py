"""ledger.py — fixed-geometry Toffoli-equivalent pricing vs prompt section 2 table.

All constants are anchors calibrated on the baseline/ancestor stage counts
(normalization 47-66, lookup 169 CCX for the 256-entry table, inner curvature
rows 125, outer+uncompute 783 CCX-equiv over ~175 width bits, cleanup 97-100,
rotation C = 7.2 per rotation at baseline margin).  Everything here is a paper
estimate, not official verifier evidence.

Usage: python ledger.py [--s5 out/analysis/screen5_cd_B7.json] [--json out]
"""
from __future__ import annotations
import sys, json, math, argparse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from screen_core import rotation_cost_C

# ---- stage anchors (Toffoli-equivalents) ----
NORM = 66          # baseline normalization & exponent packing (47 if improved)
LOOKUP_256 = 169   # baseline shared lookup for 256 entries
INNER_BASE = 125   # baseline curvature rows
OUTER_PER_BIT = 783 / 175.0   # outer+uncompute CCX-equiv per row width bit
CLEANUP = 100      # baseline late cleanup (97 static anchor; 100 conservative)

# rotation cost per rotation at a given margin (from verifier cost model)


def lookup_cost(L):
    """Shared-prefix MBU decoder cost for L table entries.

    Two measured anchors: (256 entries, 169 CCX) incumbent; survey's 126-AND for
    128 entries.  Power-law fit; conservative variant is linear.
    """
    a = LOOKUP_256 * (L / 256.0) ** math.log(126.0 / LOOKUP_256, 2)  # from (128,126)
    lin = LOOKUP_256 * L / 256.0
    return a, lin


def price(lines, n_rot, margin_units, label=""):
    """lines: dict of named Toffoli counts; n_rot & margin from numeric screen."""
    c_rot, eps = rotation_cost_C(margin_units, n_rot)
    tof = sum(lines.values())
    C = tof + c_rot
    return dict(label=label, lines=lines, n_rot=n_rot, eps=eps, c_rot=c_rot,
                C=C, score_at_Q62=62 * C,
                goal_ok=(62 * C) <= 87429,
                strong_ok=(62 * C) <= 90000,
                gain_ok=(62 * C) <= 95368.925)


def table_rows():
    """Prompt section 2 goal table (adjusted per column, C at that Q)."""
    return [
        # (Q, C_goal, score)
        (62, 1410, 87429), (60, 1500, 90000), (58, 1552, 90064),
        (56, 1607, 90011), (54, 1666, 90002), (52, 1731, 90034),
        (50, 1800, 90011), (48, 1875, 90015), (46, 1957, 90038),
        (44, 2045, 90004), (42, 2143, 90012), (40, 2246, 89859),
    ]


def print_report(rows):
    print(f"{'label':42s} {'Q':>3} {'C':>8} {'Q*C':>9}  {'goal':>4} {'strong':>6} {'gain':>5}")
    for r in rows:
        Q = 62
        print(f"{r['label'][:42]:42s} {Q:>3} {r['C']:>8.1f} {r['score_at_Q62']:>9.0f} "
              f"{'YES' if r['goal_ok'] else 'no':>4} "
              f"{'YES' if r['strong_ok'] else 'no':>6} "
              f"{'YES' if r['gain_ok'] else 'no':>5}")
        for k, v in r['lines'].items():
            print(f"    - {k:36s} {v:8.1f}")
        print(f"    - {'rotations (n=%.0f, c=%.2f each)' % (r['n_rot'], r['c_rot'] / max(r['n_rot'], 1)):36s} {r['c_rot']:8.1f}   eps={r['eps']:.3e}")


def load_s5(path):
    """Build ledger lines from a screen5 result JSON."""
    d = json.loads(Path(path).read_text())
    L = d.get('nleaf', 256)
    total_width = d['total_outer_width']
    margin = d['final_min_margin_units']
    # rotation estimate: data-driven union + parity + safety margin
    n_rot = d['n_rot_union'] + 2
    l_est, l_lin = lookup_cost(L)
    lines = dict(
        normalization=NORM,
        lookup=l_est,
        inner=INNER_BASE * 12 / 10.0,  # k=14, I0=2 -> 12 curvature rows vs 10 baseline
        outer_uncompute=OUTER_PER_BIT * total_width,
        cleanup=CLEANUP,
    )
    return [price(lines, n_rot, margin, f"s5 L={L} F1={d.get('F1')} w={total_width}"),
            price(lines | dict(lookup=l_lin), n_rot, margin,
                  f"s5 L={L} (linear lookup)" )]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--s5", type=str, default="out/analysis/screen5_cd_B7.json")
    a = ap.parse_args()
    rows = []
    rows += load_s5(a.s5)
    print_report(rows)


if __name__ == "__main__":
    main()
