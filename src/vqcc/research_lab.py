"""Fast Experiment Lab #7:
Check Y_rec vs angle_words / delta_k across k=0..14 AND test k=0 interleaved basis + C_P structure!
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path
from typing import Any

import numpy as np

from vqcc.research_audit import _redact
from vqcc.verifier_runner import VerifierPaths


def gf2_rank(M: np.ndarray) -> int:
    if M.size == 0:
        return 0
    m = M.copy()
    r = 0
    for col in range(m.shape[1]):
        piv = np.where(m[r:, col] == 1)[0]
        if len(piv) == 0:
            continue
        pr = r + int(piv[0])
        if pr != r:
            m[[r, pr]] = m[[pr, r]]
        xr = np.where(m[:, col] == 1)[0]
        xr = xr[xr != r]
        m[xr] ^= m[r]
        r += 1
    return r


def run_check(dfth_dir: Path, vpaths: VerifierPaths, km: Any) -> dict[str, Any]:
    sys.path.insert(0, str(vpaths.verifiers_dir))
    sys.path.insert(0, str(vpaths.kickmix_dir))
    from dfthcsos.verify import load_tree_edges
    from dfthcsos.scoreinfra.circuits import recover_words_from_circuits
    from vqcc.optimizers.dfthcsos_opt import _gf2_solve_packed

    npz_path = dfth_dir / "submission.npz"
    z = np.load(npz_path, allow_pickle=False)
    angle_words = np.array(z["angle_words"], dtype=np.int64)
    A, num_angles = angle_words.shape
    brot = max(1, int(angle_words.max()).bit_length())
    tree_edges = load_tree_edges(None, dfth_dir)

    # Compute dead entries
    vec = np.zeros((A, num_angles + 1), dtype=np.float64)
    vec[:, 0] = 1.0
    amp = np.zeros((A, num_angles), dtype=np.float64)
    scale = float(1 << (brot - 1))
    for idx, (p, c) in enumerate(tree_edges):
        amp[:, idx] = np.abs(vec[:, p])
        ang = np.pi * angle_words[:, idx] / scale
        pv, cv = vec[:, p].copy(), vec[:, c].copy()
        co, si = np.cos(ang), np.sin(ang)
        vec[:, p] = co * pv - si * cv
        vec[:, c] = si * pv + co * cv
    dead = amp < 1e-13

    # Recover words using official verifier helper!
    circuits = [km.Circuit.from_file(str(dfth_dir / f"angle_k_{k}.kmb"), format="kmb") for k in range(15)]
    rec_words, _, _ = recover_words_from_circuits(
        circuits, num_vectors=A, num_angles=num_angles, shots_per_address=1, seed=0
    )

    word_diff = rec_words ^ angle_words
    diff_live = int(((word_diff != 0) & (~dead)).sum())
    diff_dead = int(((word_diff != 0) & dead).sum())

    # Check per-k algebra with rec_words delta AND angle_words delta!
    per_k = []
    for k in range(15):
        # delta computed by circuit k is rec_words[:, 5k:5k+5] ^ rec_words[:, 5k-5:5k] (if k>0)
        if k == 0:
            dk_rec = rec_words[:, 0:5]
            dk_orig = angle_words[:, 0:5]
        else:
            dk_rec = rec_words[:, 5*k:5*(k+1)] ^ rec_words[:, 5*(k-1):5*k]
            dk_orig = angle_words[:, 5*k:5*(k+1)] ^ angle_words[:, 5*(k-1):5*k]

        Y_rec = np.stack([(dk_rec >> b) & 1 for b in range(brot)], axis=-1).reshape(A, 35)
        Y_orig = np.stack([(dk_orig >> b) & 1 for b in range(brot)], axis=-1).reshape(A, 35)

        addr = np.arange(A, dtype=np.int64)
        X = np.stack([((addr >> i) & 1).astype(np.uint8) for i in range(11)], axis=1)
        X_aug = np.concatenate([np.ones((A, 1), dtype=np.uint8), X], axis=1)
        _, _, R1_rec = _gf2_solve_packed(X_aug, Y_rec)
        _, _, R1_orig = _gf2_solve_packed(X_aug, Y_orig)

        per_k.append({
            "k": k,
            "rk_Y_orig": gf2_rank(Y_orig),
            "rk_Y_rec": gf2_rank(Y_rec),
            "rk_R1_orig": gf2_rank(R1_orig),
            "rk_R1_rec": gf2_rank(R1_rec),
            "dead_in_k": int(dead[:, 5*k:5*(k+1)].sum()),
            "changed_words_in_k": int((word_diff[:, 5*k:5*(k+1)] != 0).sum()),
        })

    # Inspect exact ops of angle_k_9 around CCX #0..#5 (after basis!) to see if anything else changed,
    # AND check angle_k_0 basis vs out CCX interleaving!
    c0_ops = [ln for ln in str(circuits[0]).splitlines() if ln and not ln.startswith(("APPEND_TO_REGISTER", "REGISTER"))]
    c0_events = []
    for i, ln in enumerate(c0_ops):
        if ln.startswith(("CCX ", "HMR ")):
            p = ln.split()
            if ln.startswith("CCX "):
                tgt = int(p[3][1:])
                kind = "B" if tgt >= 46 else "O"
            else:
                tgt = int(p[1][1:])
                kind = "H"
            c0_events.append(f"{kind}{tgt}")

    return {
        "rec_vs_orig_diff_live_words": diff_live,
        "rec_vs_orig_diff_dead_words": diff_dead,
        "per_k": per_k,
        "c0_event_stream_len": len(c0_events),
        "c0_events_compressed_sample": c0_events[:120],
        "c0_events_mid": c0_events[120:260],
    }


def run_lab(work_dir: Path) -> dict[str, Any]:
    out: dict[str, Any] = {}
    try:
        vpaths = VerifierPaths.discover(work_dir)
        sys.path.insert(0, str(vpaths.kickmix_dir))
        import kickmix as km
        out["res"] = run_check(work_dir / "downloads" / "release_candidate" / "dfthcsos", vpaths, km)
    except Exception:
        out["err"] = traceback.format_exc()
    return out


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--work-dir", default=".")
    args = p.parse_args()
    work_dir = Path(args.work_dir).resolve()
    res = run_lab(work_dir)
    res_dir = work_dir / "research"
    res_dir.mkdir(parents=True, exist_ok=True)
    text = _redact(json.dumps(res, indent=2, default=str))
    (res_dir / "deep_anatomy.json").write_text(text + "\n", encoding="utf-8")
    print(f"Wrote research/deep_anatomy.json ({len(text):,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
