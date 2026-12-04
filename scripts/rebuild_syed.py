#!/usr/bin/env python3
"""Build the Syed Asad Ali generator set (v12 line) on a CPython 3.13 runner.

Usage:
    python scripts/rebuild_syed.py --generators /path/to/generators \
        --kickmix /path/to/kickmix --verifiers /path/to/verifiers --out build/syed

Runs each generator's build.sh (interface: ENGINE_DIR VERIFIERS_DIR OUT_DIR),
sha256-checks the outputs against the generators' SHA256SUMS, and runs the
official verifiers (reduced shots for invsqrt/dqi, full for chemistry).
Receipt JSON is written to <out>/../syed_receipt.json for committing.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import time


def sha256_file(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_sums(gen: pathlib.Path) -> dict[str, str]:
    sums = {}
    f = gen / "SHA256SUMS"
    if f.exists():
        for line in f.read_text().splitlines():
            m = re.match(r"([0-9a-f]{64})\s+\*?(.+)", line.strip())
            if m:
                sums[m.group(2).lstrip("*")] = m.group(1)
    return sums


def run_build(task: str, gen: pathlib.Path, kickmix: pathlib.Path,
              verifiers: pathlib.Path, out: pathlib.Path, log: list) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    cmd = ["bash", str(gen / "build.sh"), str(kickmix), str(verifiers), str(out)]
    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=7200,
                       env=dict(os.environ, PY=sys.executable))
    rec = {"task": task, "cmd": " ".join(cmd), "exit": p.returncode,
           "seconds": round(time.time() - t0, 1)}
    rec["stdout_tail"] = "\n".join((p.stdout or "").strip().splitlines()[-15:])
    rec["stderr_tail"] = "\n".join((p.stderr or "").strip().splitlines()[-15:])
    log.append(rec)
    return rec


def check_outputs(gen: pathlib.Path, out: pathlib.Path) -> dict:
    sums = read_sums(gen)
    res = {}
    for name, want in sums.items():
        p = out / name
        if p.exists():
            got = sha256_file(p)
            res[name] = {"sha256": got, "expected": want, "match": got == want,
                         "size": p.stat().st_size}
        else:
            res[name] = {"present": False, "expected": want}
    return res


def verify(out: pathlib.Path, kickmix: pathlib.Path, verifiers: pathlib.Path,
           shots: dict) -> dict:
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(kickmix), str(verifiers), env.get("PYTHONPATH", "")])
    env["OPENBLAS_NUM_THREADS"] = "1"
    res = {}
    py = sys.executable

    def one(name, cmd, timeout):
        t0 = time.time()
        try:
            p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            res[name] = {"exit": "TIMEOUT", "seconds": timeout}
            return
        except Exception as err:  # noqa: BLE001
            res[name] = {"exit": f"EXC {err!r}"}
            return
        r = {"exit": p.returncode, "seconds": round(time.time() - t0, 1)}
        out_txt = (p.stdout or "").strip()
        for line in reversed(out_txt.splitlines()):
            if line.strip().startswith("{"):
                try:
                    r["result"] = json.loads(line)
                    break
                except Exception:
                    pass
        if "result" not in r:
            r["stdout_tail"] = "\n".join(out_txt.splitlines()[-10:])
            r["stderr_tail"] = "\n".join((p.stderr or "").strip().splitlines()[-10:])
        res[name] = r

    inv = out / "invsqrt.kmb"
    if inv.exists():
        one("invsqrt", [py, str(verifiers / "invsqrt" / "verify_submission_invsqrt.py"),
                        str(inv), "--max-x", str(shots["invsqrt_max_x"]),
                        "--shots-per-x", str(shots["invsqrt_shots"]),
                        "--salt", "syed-smoke"], 3600)
    dqi = out / "dqi.kmb"
    if dqi.exists():
        one("dqi", [py, str(verifiers / "dqi" / "verify_submission_dqi.py"), str(dqi),
                    "--num-shots", str(shots["dqi"]), "--batch-size", "256",
                    "--log2-delta", "-10.0", "--salt", "syed-smoke"], 5400)
    chem = None
    for cand in (out / "dfthcsos", out, out.parent / "dfthcsos"):
        if cand.is_dir() and (cand / "submission.npz").exists():
            chem = cand
            break
    if chem is not None:
        one("chemistry", [py, str(verifiers / "dfthcsos" / "verify.py"), str(chem),
                          "--salt", "syed-smoke"], 7200)
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--generators", required=True, type=pathlib.Path)
    ap.add_argument("--kickmix", required=True, type=pathlib.Path)
    ap.add_argument("--verifiers", required=True, type=pathlib.Path)
    ap.add_argument("--out", required=True, type=pathlib.Path)
    ap.add_argument("--dqi-shots", type=int, default=1024)
    ap.add_argument("--invsqrt-max-x", type=int, default=4096)
    ap.add_argument("--invsqrt-shots", type=int, default=1)
    args = ap.parse_args()

    gen_root = args.generators.resolve()
    out_root = args.out.resolve()
    receipt: dict = {"python": sys.version, "generators": str(gen_root),
                     "kickmix_dir": str(args.kickmix),
                     "verifiers_dir": str(args.verifiers),
                     "kickmix_sha256": None, "tasks": {}}
    km = args.kickmix.resolve() / "kickmix.so"
    if km.exists():
        receipt["kickmix_sha256"] = sha256_file(km)

    log: list = []
    for task in ("invsqrt", "dqi", "dfthcsos"):
        gen = gen_root / task
        if not (gen / "build.sh").exists():
            receipt["tasks"][task] = {"skip": "no build.sh"}
            continue
        out = out_root / task
        rec = run_build(task, gen, args.kickmix, args.verifiers, out, log)
        log[-1]["kickmix_dir_exists"] = (args.kickmix / "kickmix.so").exists()
        log[-1]["verifiers_dir_exists"] = (args.verifiers / "invsqrt").exists()
        found = list(out.rglob("invsqrt.kmb")) + list(out.rglob("dqi.kmb")) \
            + list(out.rglob("submission.npz"))
        search_root = out
        if found:
            common = os.path.commonpath([str(f.parent) for f in found])
            search_root = pathlib.Path(common)
        rec["outputs"] = check_outputs(gen, search_root)
        rec["pins_ok"] = all(v.get("match") for v in rec["outputs"].values()) \
            if rec["outputs"] else None
        receipt["tasks"][task] = rec

    flat = out_root
    if (out_root / "invsqrt" / "invsqrt.kmb").exists():
        flat = out_root / "invsqrt"
    receipt["verification"] = verify(
        flat, args.kickmix, args.verifiers,
        {"dqi": args.dqi_shots, "invsqrt_max_x": args.invsqrt_max_x,
         "invsqrt_shots": args.invsqrt_shots})
    receipt["build_log"] = log

    dest = out_root.parent / "syed_receipt.json"
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(receipt, indent=2))
    except Exception as err:  # noqa: BLE001
        print("receipt write failed:", repr(err), file=sys.stderr)
        pathlib.Path("syed_receipt.json").write_text(json.dumps(receipt, indent=2))
    print(json.dumps({"kickmix_sha256": receipt["kickmix_sha256"],
                      "pins": {t: r.get("pins_ok") for t, r in receipt["tasks"].items()
                               if isinstance(r, dict)},
                      "verification": {k: (v.get("exit"),
                                           (v.get("result") or {}).get("score"))
                                       for k, v in receipt["verification"].items()}},
                     indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())