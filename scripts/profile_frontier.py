#!/usr/bin/env python3
"""Download the verified 33.62344 Apache-2.0 baseline components (goodpjw2008 V6),
upstream generator source notebooks, and produce exact structural profiles of:
  - invsqrt.kmb (19ac00a3)
  - dfthcsos/angle_k_0..14.kmb + submission.npz (738527f3)
  - dqi.kmb (3fb3bafb)
Also stages the small Apache-2.0 circuits (invsqrt.kmb + dfthcsos/, ~7.3 MB) under
`assets/baseline/` (with full LICENSE/NOTICE attribution) for rapid local verification.
`dqi.kmb` (1.015 GB) is NEVER committed to Git — only profiled and kept in CI artifacts.
"""

from __future__ import annotations

import collections
import hashlib
import io
import json
import pathlib
import re
import shutil
import time
import urllib.parse
import zipfile
from typing import Any

import kickmix as km
import numpy as np
import requests

ROOT = pathlib.Path.cwd()
WORK = ROOT / "raw_profile_tmp"
ASSETS = ROOT / "assets" / "baseline"
PROFILES = ROOT / "data" / "profiles"
UPSTREAM_SRC = ROOT / "submissions" / "upstream_generators"

UPSTREAM_NOTEBOOKS = [
    "aaronflouro/pushing-the-limits-bundle-apache-2-0",
    "b05204047elias/vqcc-33-40-sota-deferred-phase-repair",
    "maoxin123/qcc-33-328-36-qubit-invsqrt-at-60-566",
    "konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051",
    "goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285",
    "atakanaldemir/qcc-gap-3-residue-repair-and-c43-native-compiler",
    "manwithacat/vqcc-hedge-wizardry-notebook",
    "tonylica/quantum-ai-32-85306-ready",
    "b05204047elias/when-fewer-qubits-cost-less",
    "evgendvorkin/google-quantum-ai-deep-eda-with-analogies",
]


def sha256_file(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_nb_py(src_str: str, out_py: pathlib.Path) -> int:
    try:
        nb = json.loads(src_str)
        lines = []
        for idx, c in enumerate(nb.get("cells", [])):
            ct = c.get("cell_type", "")
            s = c.get("source", "")
            if isinstance(s, list):
                s = "".join(s)
            if ct == "markdown":
                lines.append(f"\n# %% [markdown] (cell {idx})\n")
                for ln in s.splitlines():
                    lines.append(f"# {ln}\n")
            elif ct == "code":
                lines.append(f"\n# %% [code] (cell {idx})\n{s}\n")
        text = "".join(lines)
        out_py.write_text(text, encoding="utf-8")
        return len(text.splitlines())
    except Exception:
        out_py.write_text(src_str, encoding="utf-8")
        return len(src_str.splitlines())


def profile_small_circuit(path: pathlib.Path, dump_head_lines: int = 80) -> dict[str, Any]:
    c = km.Circuit.from_file(path, format="kmb")
    ops = dict(c.operation_statistics())
    buf = io.StringIO()
    c.to_file(buf, format="kmx")
    kmx_lines = buf.getvalue().splitlines()
    info_tags = [ln.strip() for ln in kmx_lines if ln.strip().startswith("INFO_TAG")]
    z_pows = [ln.strip() for ln in kmx_lines if "Z_POW" in ln]
    regs = {k: len(v) for k, v in c.register_data.items()}
    return {
        "file": path.name,
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "num_qubits": c.num_qubits,
        "num_bits": c.num_bits,
        "num_registers": c.num_registers,
        "registers": regs,
        "op_stats": ops,
        "kmx_line_count": len(kmx_lines),
        "info_tag_count": len(info_tags),
        "info_tags_sample": info_tags[:60],
        "z_pow_count": len(z_pows),
        "z_pow_sample": z_pows[:40],
        "kmx_head": kmx_lines[:dump_head_lines],
        "kmx_tail": kmx_lines[-40:],
    }


def profile_dfthcsos_npz(npz_path: pathlib.Path) -> dict[str, Any]:
    with np.load(npz_path, allow_pickle=False) as z:
        out: dict[str, Any] = {"sha256": sha256_file(npz_path), "arrays": {}}
        for k in z.files:
            a = z[k]
            info: dict[str, Any] = {"shape": list(a.shape), "dtype": str(a.dtype), "nbytes": int(a.nbytes)}
            if a.dtype.kind == "f" and a.size > 0:
                info["min"] = float(np.min(a))
                info["max"] = float(np.max(a))
                info["exact_zeros"] = int(np.sum(a == 0.0))
                info["near_zeros_1e-6"] = int(np.sum(np.abs(a) < 1e-6))
                info["l2"] = float(np.linalg.norm(a))
            out["arrays"][k] = info
        W = z["W"].astype(np.float64)
        U = z["U"].astype(np.float64)
        H2_I = z["H2_I"].astype(np.float64)
        tree = z["tree_edges"].astype(np.int64)
        out["tree_edges"] = tree.tolist()
        # Per-group stats
        R, B, C = W.shape
        out["R"], out["B"], out["C"] = int(R), int(B), int(C)
        out["group_W_l1"] = [float(np.sum(np.abs(W[r]))) for r in range(R)]
        out["group_W_zeros"] = [int(np.sum(W[r] == 0.0)) for r in range(R)]
        out["group_dead_bases"] = [int(np.sum(np.all(W[r] == 0.0, axis=1))) for r in range(R)]
        out["group_dead_copies"] = [int(np.sum(np.all(W[r] == 0.0, axis=0) & (H2_I[r] == 0.0))) for r in range(R)]
        # Effective rank of W[r] (B x C)
        svs = [np.linalg.svd(W[r], compute_uv=False) for r in range(R)]
        out["group_W_sv_min"] = [float(s[-1]) for s in svs]
        out["group_W_sv_max"] = [float(s[0]) for s in svs]
        return out


def profile_dqi_kmb(path: pathlib.Path) -> dict[str, Any]:
    t0 = time.time()
    c = km.Circuit.from_file(path, format="kmb")
    load_s = round(time.time() - t0, 2)
    ops = dict(c.operation_statistics())
    total_ops = sum(ops.values())
    regs = {k: len(v) for k, v in list(c.register_data.items())[:10]}
    return {
        "file": path.name,
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "load_seconds": load_s,
        "num_qubits": c.num_qubits,
        "num_bits": c.num_bits,
        "num_registers": c.num_registers,
        "registers_sample": regs,
        "op_stats": ops,
        "total_ops": int(total_ops),
        "static_toffoli_like": int(ops.get("CCX", 0) + ops.get("CCZ", 0) + ops.get("CSWAP", 0)),
    }


def main() -> int:
    WORK.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)
    PROFILES.mkdir(parents=True, exist_ok=True)
    UPSTREAM_SRC.mkdir(parents=True, exist_ok=True)

    sess = requests.Session()
    sess.headers["User-Agent"] = "Mozilla/5.0"

    # 1. Pull goodpjw2008 V6 submission.zip (144.33 MB, best public 33.62344 table 738527f3)
    print("=== [1/4] Downloading goodpjw2008 V6 submission.zip ===")
    out_api = "https://www.kaggle.com/api/v1/kernels/output?userName=goodpjw2008&kernelSlug=qcc-past-the-one-norm-kink-lb-33-62344"
    odata = sess.get(out_api, timeout=60).json()
    zip_url = None
    for f in odata.get("files", []):
        if f.get("fileName") == "submission.zip":
            zip_url = f["url"]
            break
    assert zip_url, "Could not find submission.zip URL in goodpjw2008 output"
    sub_zip = WORK / "submission.zip"
    with sess.get(zip_url, stream=True, timeout=300) as r:
        r.raise_for_status()
        with sub_zip.open("wb") as fh:
            for chunk in r.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    fh.write(chunk)
    print(f"Downloaded submission.zip: {sub_zip.stat().st_size:,} bytes")

    extracted = WORK / "extracted"
    extracted.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(sub_zip, "r") as zf:
        zf.extractall(extracted)

    # Stage small Apache-2.0 files (~7.3 MB) into assets/baseline/
    shutil.copy2(extracted / "invsqrt.kmb", ASSETS / "invsqrt.kmb")
    df_dst = ASSETS / "dfthcsos"
    if df_dst.exists():
        shutil.rmtree(df_dst)
    shutil.copytree(extracted / "dfthcsos", df_dst)
    (ASSETS / "ATTRIBUTION.md").write_text(
        "# Baseline Public Frontier Components (Apache-2.0)\n\n"
        "Source notebook: `goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62344` (V6, Public LB 33.62344)\n\n"
        "- `invsqrt.kmb` (`19ac00a3`): Aaron Flouro (`aaronflouro/vqcc-33-62172-bundle`, Apache-2.0), "
        "building on Elias T.-H. Shieh's deferred phase repair and maoxin123's 36-qubit circuit.\n"
        "- `dfthcsos/angle_k_0..14.kmb`: Aaron Flouro (`aaronflouro/vqcc-33-62172-bundle`, Apache-2.0), "
        "building on Syed Asad Ali, maoxin123, and goodpjw2008.\n"
        "- `dfthcsos/submission.npz` (`738527f3`): goodpjw2008 V6 one-norm kink OWL-QN refit (`lambda_eff = 46.861527858`).\n"
        "- `dqi.kmb` (`3fb3bafb`, 1.015 GB uncompressed): excluded from Git due to size; "
        "from Konrad (`konradbhopenottaken/qcc-light-mu-selector-dqi`, Apache-2.0) on Tony Li's decoder.\n",
        encoding="utf-8",
    )

    # 2. Profile invsqrt.kmb
    print("=== [2/4] Profiling invsqrt.kmb & dfthcsos/ ===")
    inv_prof = profile_small_circuit(ASSETS / "invsqrt.kmb", dump_head_lines=100)
    (PROFILES / "invsqrt_profile.json").write_text(json.dumps(inv_prof, indent=2), encoding="utf-8")
    print("invsqrt ops:", inv_prof["op_stats"])

    # Profile angle_k_0..14.kmb
    angle_profs = []
    for k in range(15):
        ap = profile_small_circuit(df_dst / f"angle_k_{k}.kmb", dump_head_lines=120 if k in (0, 9) else 15)
        angle_profs.append(ap)
        print(f"angle_k_{k:2d}: Q={ap['num_qubits']} B={ap['num_bits']} CCX={ap['op_stats'].get('CCX',0)} CSWAP={ap['op_stats'].get('CSWAP',0)} CCZ={ap['op_stats'].get('CCZ',0)} HMR={ap['op_stats'].get('HMR',0)} CX={ap['op_stats'].get('CX',0)}")
    (PROFILES / "dfthcsos_angles_profile.json").write_text(json.dumps(angle_profs, indent=2), encoding="utf-8")

    npz_prof = profile_dfthcsos_npz(df_dst / "submission.npz")
    (PROFILES / "dfthcsos_npz_profile.json").write_text(json.dumps(npz_prof, indent=2), encoding="utf-8")

    # 3. Profile dqi.kmb
    print("=== [3/4] Profiling dqi.kmb (1.015 GB) ===")
    dqi_prof = profile_dqi_kmb(extracted / "dqi.kmb")
    (PROFILES / "dqi_profile.json").write_text(json.dumps(dqi_prof, indent=2), encoding="utf-8")
    print("dqi profile:", json.dumps(dqi_prof, indent=2))

    # 4. Pull upstream generator notebooks (code only -> tiny .py!)
    print("=== [4/4] Pulling upstream generator source code ===")
    up_status = {}
    for ref in UPSTREAM_NOTEBOOKS:
        owner, slug = ref.split("/", 1)
        u = f"https://www.kaggle.com/api/v1/kernels/pull?userName={urllib.parse.quote(owner)}&kernelSlug={urllib.parse.quote(slug)}"
        r = sess.get(u, timeout=60)
        if r.status_code == 200 and r.text.strip():
            data = r.json()
            src = (data.get("blob") or {}).get("source", "")
            meta = data.get("metadata") or {}
            fname = f"{owner}__{slug}.py"
            nlines = extract_nb_py(src, UPSTREAM_SRC / fname)
            up_status[ref] = {"status": 200, "lines": nlines, "title": meta.get("title"), "version": meta.get("currentVersionNumber")}
            print(f"  OK {ref} -> {nlines} lines")
        else:
            up_status[ref] = {"status": r.status_code}
            print(f"  SKIP {ref} (status={r.status_code})")
    (PROFILES / "upstream_generators_index.json").write_text(json.dumps(up_status, indent=2), encoding="utf-8")

    # Also check contents of konradbhopenottaken/qcc-light-mu-selector-dqi and aaronflouro/vqcc-33-62172-bundle for generator scripts
    for dref in ("aaronflouro/vqcc-33-62172-bundle", "konradbhopenottaken/qcc-light-mu-selector-dqi"):
        owner, dslug = dref.split("/", 1)
        rf = sess.get(f"https://www.kaggle.com/api/v1/datasets/list/{owner}/{dslug}", timeout=45)
        if rf.status_code != 200:
            rf = sess.get(f"https://www.kaggle.com/api/v1/datasets/view/{owner}/{dslug}", timeout=45)
        (PROFILES / f"dataset_{owner}__{dslug}.json").write_text(rf.text[:50000], encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
