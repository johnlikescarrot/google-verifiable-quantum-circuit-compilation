"""Chemistry (dfthcsos) lambda_eff / angle-quantisation sensitivity driver.

Uses ONLY the competition's own metric code (verifiers/dfthcsos/scoreinfra) so every number
here is the number Kaggle would compute for the same factorisation + word table.

Run:  python scripts/chem_sensitivity.py --work /tmp/work --factor <submission.npz> [--out report.json]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True, help="dir holding verifiers/ and the decompressed FCIDUMP")
    ap.add_argument("--factor", required=True, help="submission.npz to study")
    ap.add_argument("--base-cost", type=float, default=None, help="cost of the shipped loaders (for delta columns)")
    ap.add_argument("--base-toffoli", type=float, default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    work = Path(args.work).resolve()
    sys.path.insert(0, str(work / "verifiers"))
    import numpy.lib.format as npformat  # noqa: E402
    from dfthcsos.scoreinfra.reference import load_reference, check_fcidump, load_factorization  # noqa: E402
    from dfthcsos.scoreinfra.dfthc_math import (  # noqa: E402
        evaluate_dfthc_vectors,
        evaluate_dfthc_angle_words,
        symmetric_from_lower,
        reconstruct_u_vectors,
    )

    import zipfile as _zipfile

    def load_any(path):
        """Read every .npy member of an npz (load_factorization filters angle_words out)."""
        out = {}
        with _zipfile.ZipFile(path) as zf:
            for name in zf.namelist():
                if name.endswith(".npy"):
                    with zf.open(name) as fh:
                        out[Path(name).stem] = npformat.read_array(fh, allow_pickle=False)
        return out

    ref = load_reference(check_fcidump())
    params = load_any(args.factor)
    U = np.asarray(params["U"], dtype=np.float64)
    W = np.asarray(params["W"], dtype=np.float64)
    H2 = np.asarray(params["H2_I"], dtype=np.float64)

    words = np.asarray(params["angle_words"]) if "angle_words" in params else None
    tree = np.asarray(params["tree_edges"]) if "tree_edges" in params else None
    if words is None:
        raise SystemExit("the npz has no angle_words: pass the factorisation archive (the one with 3976x75 words)")
    S = symmetric_from_lower(np.asarray(params["Hsym_lower"]), 76)
    print(f"factorisation: U{U.shape} W{W.shape} H2{H2.shape} words={None if words is None else words.shape}")

    # The verifier fixes (S, beta_1) to the provided baseline's; reproduce that here.
    from dfthcsos.scoreinfra.reference import load_fixed_shifts  # noqa: E402
    fixed = load_fixed_shifts()
    S = symmetric_from_lower(np.asarray(fixed["Hsym_lower"]), 76)
    beta_1 = float(np.asarray(fixed["H1_I"]).ravel()[0]) if np.asarray(fixed["H1_I"]).size else 0.0
    print(f"beta_1 from fixed shifts: {beta_1!r}")

    def evaluate(w, Wc, h2, label):
        t0 = time.time()
        u_all = reconstruct_u_vectors(w / (1 << (brot - 1)), tree)
        m = evaluate_dfthc_vectors(u_all, w, Wc, S, beta_1, ref, energy_upper=-22140.27335)
        m["label"] = label
        m["seconds"] = round(time.time() - t0, 2)
        return m

    rows = []
    # Word-level evaluation: everything below starts from the words as shipped.
    def evaluate_words(wq, label, brot=12):
        t0 = time.time()
        m = evaluate_dfthc_angle_words(wq, W, H2, S, beta_1, ref, brot=brot,
                                      tree_edges=tree, energy_upper=-22140.27335)
        m["label"] = label
        m["seconds"] = round(time.time() - t0, 2)
        return m

    base = evaluate_words(words, "baseline words (7-bit, as shipped)")
    rows.append(base)
    print(json.dumps({k: v for k, v in base.items() if k != "seconds"}, indent=2, default=float))

    # Word rounding: flipping the last bit of every word is the quantisation floor.
    flip = words ^ 1
    rows.append(evaluate_words(flip, "words with the low bit flipped (quantisation probe)"))

    # Drop the word table by one bit (7 -> 6 bits of precision): cheaper to load?
    rows.append(evaluate_words(words >> 1, "words >> 1 (one bit coarser)"))

    # Pure lambda_eff probes (no circuit change): scale the fitted weights.
    #   lambda_eff = sqrt(E_gap (2 Lambda - E_gap)); Lambda = |eig|_1 + lambda_H2.
    # The cost is lambda_eff * T * Q; a word-table change that lowers brot lowers T too.
    for shift in (1, 2):
        rows.append(evaluate_words(words >> shift, f"words >> {shift} (probe)"))

    print("\n%-34s %12s %12s %12s %10s %10s" % ("variant", "lambda_eff", "E_gap", "Lambda", "e1 (mHa)", "e2 (mHa)"))
    for r in rows:
        le = r.get("lambda_eff")
        print("%-34s %12s %12.6f %10.4f %10.4f %10.4f" % (
            r["label"],
            f"{le:.9f}" if isinstance(le, float) else str(le),
            r.get("E_gap", float("nan")),
            r.get("Lambda", float("nan")),
            1000 * r.get("error_1", float("nan")),
            1000 * r.get("error_2", float("nan")),
        ))

    if args.out:
        Path(args.out).write_text(json.dumps(rows, indent=2, default=float) + "\n")
        print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
