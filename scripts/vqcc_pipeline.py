#!/usr/bin/env python3
"""End-to-end VQCC pipeline: vendor upstream -> rebuild circuits -> verify -> submission.zip.

Runs inside GitHub Actions (Python 3.13, 4 cores, 16 GB) or locally.

Design notes
------------
* Upstream sources are fetched as provenance-pinned tarballs and extracted with Python's
  tarfile (the sandbox has no git push access for partial clones, and this keeps the exact
  commit hash in one place).
* A *profile* selects which generator line is rebuilt and which optional overrides / local
  searches are applied on top.  `profile.json` becomes the reproducibility record.
* Verifiers are always run with the competition's own ``kickmix.so`` (hash-pinned), i.e. the
  same engine Kaggle executes.
* Everything that must travel between downstream jobs is written under ``--work``.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import lzma
import os
import shutil
import subprocess
import sys
import tarfile
import textwrap
import time
import urllib.request
import zipfile
from pathlib import Path

# --------------------------------------------------------------------------------------
# Pins
# --------------------------------------------------------------------------------------
PINNED_KICKMIX_SHA = "c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e"

UPSTREAM = {
    "maxoubvd/google-quantum-ai": {
        "commit": "8b8630ceebbac8320b0df98533b4af6aa700782d",
        "tarball": "https://codeload.github.com/maxoubvd/google-quantum-ai/tar.gz/8b8630ceebbac8320b0df98533b4af6aa700782d",
        "members": [
            "google-verifiable-quantum-circuit-compilation/verifiers",
            "google-verifiable-quantum-circuit-compilation/kickmix",
            "google-verifiable-quantum-circuit-compilation/sample_submission",
            "third_party/tonylica-32-85306-task-generators",
            "third_party/syed3000-vqcc-own-circuit-portfolio-v12",
        ],
    },
    "manwithacat/vqcc-quantum-voodoo": {
        "commit": None,  # resolved below via the GitHub API when available
        "tarball": "https://codeload.github.com/manwithacat/vqcc-quantum-voodoo/tar.gz/HEAD",
        "members": [
            "vendor",
            "qv",
            "build",
        ],
    },
}

TONY_EXPECTED = {
    "invsqrt.kmb": "68eb8c13ebc75c5e443ed5a8c6357c2c77e6676c499ed1324108bf025faf1489",
    "dqi.kmb": "4b5721411adc239f61fc11c773a2358b75dfe7cb15586efae4f0459c77d77e52",
    "dfthcsos/submission.npz": "3f95076d9adf8d79a3c5247229d2f9f8ed9448f0c5dbd5032154f095da60ea34",
}
SYED_EXPECTED = {
    "invsqrt.kmb": "321aff83636214196daa9cbc9dcc9c5e12a155bcff8d9989e98b8cee40935177",
    "dqi.kmb": "7cbe8ecf6f6e9743529b574f019504bb1712ce06fbb570c719ce9d9e2c914cd9",
}

# Reference (baseline) costs, from the competition overview.
REFERENCE = {"invsqrt": 2076774.233715282, "dqi": 24439463583672.9, "dfthcsos": 3355599588.3155365}


# --------------------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------------------
def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run(cmd, cwd=None, env=None, check=True, capture=False, timeout=None):
    log("RUN " + (" ".join(map(str, cmd)) if not isinstance(cmd, str) else cmd))
    proc = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        env=env,
        shell=isinstance(cmd, str),
        capture_output=capture,
        text=capture,
        timeout=timeout,
    )
    if check and proc.returncode != 0:
        if capture:
            print(proc.stdout[-8000:] if proc.stdout else "")
            print(proc.stderr[-8000:] if proc.stderr else "", file=sys.stderr)
        raise SystemExit(f"command failed ({proc.returncode}): {cmd}")
    return proc


def download(url: str, dest: Path, retries: int = 3) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        log(f"cached {dest} ({dest.stat().st_size/1e6:.1f} MB)")
        return dest
    for attempt in range(1, retries + 1):
        try:
            log(f"download {url} -> {dest} (attempt {attempt})")
            req = urllib.request.Request(url, headers={"User-Agent": "vqcc-pipeline"})
            with urllib.request.urlopen(req, timeout=120) as resp, open(dest, "wb") as out:
                shutil.copyfileobj(resp, out, 1 << 20)
            log(f"  got {dest.stat().st_size/1e6:.1f} MB")
            return dest
        except Exception as exc:  # noqa: BLE001
            log(f"  attempt {attempt} failed: {exc}")
            time.sleep(5 * attempt)
    raise SystemExit(f"could not download {url}")


def extract_members(tar_path: Path, members: list[str], dest_root: Path) -> None:
    """Extract selected member paths from a GitHub tarball (root '<repo>-<sha>/')."""
    with tarfile.open(tar_path, "r:gz") as tf:
        root = tf.getmembers()[0].name.split("/")[0]
        wanted = []
        for name in members:
            prefix = f"{root}/{name}"
            hits = [m for m in tf.getmembers() if m.name == prefix or m.name.startswith(prefix + "/")]
            if not hits:
                raise SystemExit(f"member {name} missing from {tar_path}")
            wanted.extend(hits)
        for member in wanted:
            rel = member.name[len(root) + 1:]
            target = dest_root / rel
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            if member.isfile():
                src = tf.extractfile(member)
                with open(target, "wb") as out:
                    shutil.copyfileobj(src, out, 1 << 20)
    log(f"extracted {len(members)} member roots into {dest_root}")


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")


# --------------------------------------------------------------------------------------
# Stage: vendor
# --------------------------------------------------------------------------------------
def stage_vendor(args) -> None:
    work = Path(args.work)
    up = work / "upstream"
    for repo, spec in UPSTREAM.items():
        slug = repo.replace("/", "__")
        tar = work / "downloads" / f"{slug}.tar.gz"
        download(spec["tarball"], tar)
        root = up / slug
        if not (root / ".extracted").exists():
            target = up / slug
            if target.exists():
                shutil.rmtree(target)
            target.mkdir(parents=True)
            extract_members(tar, spec["members"], target)
            (target / ".extracted").write_text(spec["tarball"] + "\n")
        log(f"vendored {repo} -> {root}")

    # The engine folder must contain kickmix.so with the pinned hash.
    engine = work / "engine"
    engine.mkdir(parents=True, exist_ok=True)
    src = up / "maxoubvd__google-quantum-ai" / "google-verifiable-quantum-circuit-compilation" / "kickmix" / "kickmix.so"
    got = sha256_file(src)
    if got != PINNED_KICKMIX_SHA:
        raise SystemExit(f"kickmix.so hash {got} != pinned {PINNED_KICKMIX_SHA}")
    shutil.copy2(src, engine / "kickmix.so")
    shutil.copy2(src, engine / "kickmix.cpython-313-x86_64-linux-gnu.so")
    log(f"engine ready (kickmix.so {got[:12]}…)")

    # Build the verifiers tree (dfthcsos refuses to start without its FCIDUMP).
    ver = work / "verifiers"
    if ver.exists():
        shutil.rmtree(ver)
    shutil.copytree(
        up / "maxoubvd__google-quantum-ai" / "google-verifiable-quantum-circuit-compilation" / "verifiers",
        ver,
    )
    write_json(
        work / "vendor_manifest.json",
        {
            "upstream": {k: {"tarball": v["tarball"], "members": v["members"]} for k, v in UPSTREAM.items()},
            "engine_kickmix_sha256": got,
            "verifiers": {
                p.name: sha256_file(p)
                for p in sorted(ver.rglob("*.py"))
            },
        },
    )


# --------------------------------------------------------------------------------------
# Stage: build (generator invocation)
# --------------------------------------------------------------------------------------
def tonylica_build(work: Path, tasks: list[str], out_dir: Path) -> dict:
    """Rebuild the 32.85306 portfolio members from tonylica's generators."""
    gen = work / "upstream" / "maxoubvd__google-quantum-ai" / "third_party" / "tonylica-32-85306-task-generators"
    runtime = gen / "runtime" / "kickmix"
    if sha256_file(runtime / "kickmix.so") != PINNED_KICKMIX_SHA:
        raise SystemExit("tonylica runtime kickmix.so hash mismatch")
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([str(runtime), env.get("PYTHONPATH", "")])
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    results = {}
    for task in tasks:
        if task == "chemistry":
            dest = out_dir / "dfthcsos"
            dest.mkdir(parents=True, exist_ok=True)
            t0 = time.time()
            run([sys.executable, str(gen / "chemistry" / "build.py"), str(dest)], env=env)
            log(f"chemistry built in {time.time()-t0:.0f}s")
        else:
            dest = out_dir / f"{task}.kmb"
            t0 = time.time()
            run([sys.executable, str(gen / task / "build.py"), str(dest)], env=env)
            log(f"{task} built in {time.time()-t0:.0f}s")
            results[task] = sha256_file(dest)
    for name, want in TONY_EXPECTED.items():
        if name.startswith("dfthcsos/") and "chemistry" not in tasks:
            continue
        stem = "chemistry" if name.startswith("dfthcsos/") else name.replace(".kmb", "")
        if stem not in tasks:
            continue
        got = sha256_file(out_dir / name)
        status = "MATCH" if got == want else "MISMATCH"
        log(f"  {name}: {got[:16]}… want {want[:16]}… -> {status}")
        results[name] = {"got": got, "want": want, "match": got == want}
    return results


def syed_build(work: Path, task: str, out_dir: Path) -> dict:
    """Rebuild a Syed Asad Ali v12 member (invsqrt or dqi). Requires CPython 3.13."""
    base = work / "upstream" / "maxoubvd__google-quantum-ai" / "third_party" / "syed3000-vqcc-own-circuit-portfolio-v12"
    src = base / task / f"{task}_source"
    verifiers = work / "verifiers"
    engine = work / "engine"
    env = dict(os.environ)
    env["PY"] = sys.executable
    env["WORK"] = str(work / "scratch")
    (work / "scratch").mkdir(parents=True, exist_ok=True)
    run(["bash", str(src / "build.sh"), str(engine), str(verifiers), str(out_dir)], env=env)
    got = sha256_file(out_dir / f"{task}.kmb")
    want = SYED_EXPECTED[f"{task}.kmb"]
    return {f"{task}.kmb": {"got": got, "want": want, "match": got == want}}


def stage_build(args) -> None:
    work = Path(args.work)
    profile = json.loads(Path(args.profile).read_text())
    out = work / "built"
    out.mkdir(parents=True, exist_ok=True)
    log(f"profile {profile['name']}: {profile.get('description','')}")
    results = {"profile": profile, "built": {}}
    for step in profile["build"]:
        match step["generator"]:
            case "tonylica":
                results["built"].update(tonylica_build(work, step["tasks"], out))
            case "syed":
                results["built"].update(syed_build(work, step["task"], out))
            case other:
                raise SystemExit(f"unknown generator {other}")
    write_json(work / "build_report.json", results)
    if not all(v for v in results["built"].values() if isinstance(v, dict) and "match" in v and v["match"]):
        log("WARNING: at least one rebuilt member differs from the pinned hash (recorded in build_report.json)")


# --------------------------------------------------------------------------------------
# Stage: verify (official verifiers)
# --------------------------------------------------------------------------------------
def stage_verify(args) -> None:
    work = Path(args.work)
    ver = work / "verifiers"
    built = work / "built"
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([str(work / "engine"), env.get("PYTHONPATH", "")])
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    out = work / "verify"
    out.mkdir(parents=True, exist_ok=True)
    report = {"verifications": {}}

    def record(task, payload, cmd, elapsed):
        report["verifications"][task] = {
            "cmd": cmd,
            "elapsed_s": round(elapsed, 1),
            "payload": payload,
        }
        if payload.get("status") == "PASS" and payload.get("score"):
            report["verifications"][task]["ratio"] = REFERENCE.get(task, 0) / payload["score"]

    if (built / "invsqrt.kmb").exists():
        cmd = [
            sys.executable, str(ver / "invsqrt" / "verify_submission_invsqrt.py"),
            str(built / "invsqrt.kmb"), "--shots-per-x", str(args.invsqrt_shots_per_x),
        ]
        if args.invsqrt_shots_per_x == 1:
            cmd += ["--batch-size", "12"]
        if args.salt:
            cmd += ["--salt", args.salt]
        t0 = time.time()
        proc = run(cmd, env=env, capture=True, check=False)
        elapsed = time.time() - t0
        try:
            payload = json.loads(proc.stdout.strip().splitlines()[-1])
        except Exception:  # noqa: BLE001
            payload = {"status": "FAIL", "raw": (proc.stdout or "")[-4000:], "stderr": (proc.stderr or "")[-4000:]}
        log(f"invsqrt -> {payload.get('status')} score={payload.get('score')} ({elapsed:.0f}s)")
        record("invsqrt", payload, cmd, elapsed)

    if (built / "dqi.kmb").exists():
        cmd = [
            sys.executable, str(ver / "dqi" / "verify_submission_dqi.py"),
            str(built / "dqi.kmb"), "--num-shots", str(args.dqi_shots),
        ]
        if args.salt:
            cmd += ["--salt", args.salt]
        t0 = time.time()
        proc = run(cmd, env=env, capture=True, check=False)
        elapsed = time.time() - t0
        payload = {}
        for line in reversed((proc.stdout or "").strip().splitlines()):
            line = line.strip()
            if line.startswith("{") and line.endswith("}"):
                try:
                    payload = json.loads(line)
                    break
                except Exception:  # noqa: BLE001
                    continue
        if not payload:
            payload = {"status": "FAIL", "raw": (proc.stdout or "")[-4000:], "stderr": (proc.stderr or "")[-4000:]}
        log(f"dqi -> {payload.get('status')} score={payload.get('score')} ({elapsed:.0f}s)")
        record("dqi", payload, cmd, elapsed)

    if (built / "dfthcsos" / "submission.npz").exists():
        cmd = [
            sys.executable, str(ver / "dfthcsos" / "verify.py"),
            str(built / "dfthcsos"), "--shots-per-address", str(args.chem_shots),
        ]
        if args.salt:
            cmd += ["--salt", args.salt]
        t0 = time.time()
        proc = run(cmd, env=env, capture=True, check=False)
        elapsed = time.time() - t0
        try:
            payload = json.loads(proc.stdout.strip().splitlines()[-1])
        except Exception:  # noqa: BLE001
            payload = {"status": "FAIL", "raw": (proc.stdout or "")[-4000:], "stderr": (proc.stderr or "")[-4000:]}
        log(f"dfthcsos -> {payload.get('status')} score={payload.get('score')} ({elapsed:.0f}s)")
        record("dfthcsos", payload, cmd, elapsed)

    ratios = {k: v.get("ratio") for k, v in report["verifications"].items() if v.get("ratio")}
    if len(ratios) == 3:
        gm = 1.0
        for r in ratios.values():
            gm *= r
        report["geometric_mean"] = gm ** (1 / 3)
        report["ratios"] = ratios
        log(f"geometric mean = {report['geometric_mean']:.5f}  ratios={ {k: round(v,3) for k,v in ratios.items()} }")
    write_json(out / "verify_report.json", report)


# --------------------------------------------------------------------------------------
# Stage: pack (submission.zip)
# --------------------------------------------------------------------------------------
def stage_pack(args) -> None:
    work = Path(args.work)
    built = work / "built"
    out = work / "out"
    out.mkdir(parents=True, exist_ok=True)
    zip_path = out / "submission.zip"
    members = []
    if (built / "invsqrt.kmb").exists():
        members.append((built / "invsqrt.kmb", "invsqrt.kmb"))
    if (built / "dqi.kmb").exists():
        members.append((built / "dqi.kmb", "dqi.kmb"))
    chem = built / "dfthcsos"
    if chem.exists():
        for k in range(64):
            for ext in (".kmb", ".kmx"):
                p = chem / f"angle_k_{k}{ext}"
                if p.exists():
                    members.append((p, f"dfthcsos/{p.name}"))
                    break
        members.append((chem / "submission.npz", "dfthcsos/submission.npz"))

    # The zip may be stored uncompressed (Kaggle accepts both; the .kmb files barely
    # compress and a stored archive streams faster).  Use DEFLATE level 1 as a compromise.
    manifest = {}
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zf:
        for src, arc in members:
            digest = sha256_file(src)
            info = zipfile.ZipInfo(arc, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            with open(src, "rb") as fh:
                data = fh.read()
            zf.writestr(info, data)
            manifest[arc] = {"sha256": digest, "bytes": len(data)}
            log(f"  + {arc} ({len(data)/1e6:.1f} MB)")
    report = {"zip": str(zip_path.name), "bytes": zip_path.stat().st_size, "sha256": sha256_file(zip_path), "members": manifest}
    write_json(out / "submission_manifest.json", report)
    log(f"submission.zip {report['bytes']/1e6:.1f} MB sha256={report['sha256'][:16]}…")


STAGES = {"vendor": stage_vendor, "build": stage_build, "verify": stage_verify, "pack": stage_pack}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=sorted(STAGES))
    ap.add_argument("--work", required=True, help="scratch directory (not committed)")
    ap.add_argument("--profile", help="JSON profile consumed by the build stage")
    ap.add_argument("--salt", default="", help="verifier salt label")
    ap.add_argument("--invsqrt-shots-per-x", type=int, default=1)
    ap.add_argument("--dqi-shots", type=int, default=1024)
    ap.add_argument("--chem-shots", type=int, default=8)
    args = ap.parse_args()
    Path(args.work).mkdir(parents=True, exist_ok=True)
    STAGES[args.stage](args)


if __name__ == "__main__":
    main()
