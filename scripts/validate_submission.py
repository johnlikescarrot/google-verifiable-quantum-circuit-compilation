#!/usr/bin/env python3
"""Validate the layout of a VQCC submission.zip before submitting to Kaggle.

Required contents (from the competition's Submission File section):
  - invsqrt.kmb or invsqrt.kmx           (exactly one)
  - dqi.kmb or dqi.kmx                   (exactly one)
  - dfthcsos/ directory with:
      - angle_k_0 ... angle_k_<n-1> as .kmb/.kmx, numbered from 0, no gaps
      - submission.npz holding U, W, H2_I, H1_I, Hsym_lower, tree_edges

Also mirrors the metric's cheap structural checks (allowed instruction names,
qubit/bit id cap) when kickmix is importable, but never fails solely because
kickmix is missing.
"""

import pathlib
import sys
import zipfile

ALLOWED = {
    "X", "CX", "CCX", "Z", "CZ", "CCZ", "Z_POW", "NEG", "SWAP", "CSWAP",
    "R", "HMR", "BIT_INVERT", "BIT_STORE0", "BIT_STORE1",
    "PUSH_CONDITION", "POP_CONDITION", "INFO_TAG", "DEBUG_PRINT",
}
MAX_ID = 2**30 // 1536
NPZ_KEYS = {"U", "W", "H2_I", "H1_I", "Hsym_lower", "tree_edges"}


def fail(msg: str) -> None:
    print(f"::error::submission validation: {msg}")
    sys.exit(1)


def main() -> None:
    if len(sys.argv) < 2:
        fail("usage: validate_submission.py <path-to-zip>")
    path = pathlib.Path(sys.argv[1])
    if not path.is_file():
        fail(f"{path} does not exist")

    with zipfile.ZipFile(path) as zf:
        names = [n for n in zf.namelist() if not n.endswith("/")]
        print(f"zip members ({len(names)}):")
        for n in sorted(names):
            print(f"  {n}  ({zf.getinfo(n).file_size} bytes)")

        invsqrt = [n for n in names if n.endswith(("invsqrt.kmb", "invsqrt.kmx"))]
        dqi = [n for n in names if n.endswith(("dqi.kmb", "dqi.kmx"))]
        if len(invsqrt) != 1:
            fail(f"need exactly one invsqrt.kmb/.kmx, found {invsqrt}")
        if len(dqi) != 1:
            fail(f"need exactly one dqi.kmb/.kmx, found {dqi}")

        df = [n for n in names if n.startswith("dfthcsos/")]
        if not df:
            fail("no dfthcsos/ directory")
        angles = sorted(n for n in df if "/angle_k_" in n and n.endswith((".kmb", ".kmx")))
        if not angles:
            fail("no dfthcsos/angle_k_*.kmb|kmx circuits")
        idx = sorted(int(n.split("angle_k_")[1].split(".")[0]) for n in angles)
        if idx != list(range(len(idx))):
            fail(f"angle_k indices must run 0..n-1 without gaps, got {idx}")
        npz = [n for n in df if n.endswith("submission.npz")]
        if len(npz) != 1:
            fail(f"need exactly one dfthcsos/submission.npz, found {npz}")

        # Optional deep checks: instruction whitelist + id cap + npz keys.
        try:
            import kickmix  # type: ignore
        except Exception:
            kickmix = None
        if kickmix is not None:
            for member in names:
                if member.endswith((".kmb", ".kmx")):
                    with zf.open(member) as fh:
                        data = fh.read()
                    tmp = pathlib.Path("/tmp/_vqcc_check") / pathlib.Path(member).name
                    tmp.parent.mkdir(parents=True, exist_ok=True)
                    tmp.write_bytes(data)
                    circ = kickmix.Circuit.from_file(tmp, format=tmp.suffix.lstrip("."))
                    unsupported = set(circ.operation_statistics()) - ALLOWED
                    if unsupported:
                        fail(f"{member}: unsupported instructions {sorted(unsupported)}")
                    if max(circ.num_qubits, circ.num_bits) - 1 >= MAX_ID:
                        fail(f"{member}: qubit/bit id above cap")
                    print(f"  ok: {member} ({circ.num_qubits} qubits, "
                          f"{circ.num_bits} bits, {len(circ.operation_statistics())} op kinds)")
        else:
            print("kickmix not installed locally; skipping deep circuit checks")

        if kickmix is not None or True:
            npz_member = npz[0]
            with zf.open(npz_member) as fh:
                import io
                import numpy as np
                with np.load(io.BytesIO(fh.read()), allow_pickle=False) as data:
                    missing = NPZ_KEYS - set(data.files)
                    if missing:
                        fail(f"{npz_member} missing arrays: {sorted(missing)}")
                    for k in sorted(data.files):
                        print(f"  npz {k}: shape={data[k].shape} dtype={data[k].dtype}")

    print("submission layout OK")


if __name__ == "__main__":
    main()