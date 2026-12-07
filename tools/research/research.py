"""Research harness: candidate harvesting, DQI compaction, dfthcsos model search, archive assembly.

Runs on GitHub Actions together with the vendored official verifier sources
(``competition/verifier_src``).  Everything it writes is *small*: reports as JSON, candidates as
separate artifacts, and at most one archive uploaded to a GitHub Release.

Subcommands
-----------
``harvest``        collect candidate circuits from the top-10 kernels into ``work/candidates``
``dqi``            try structural simplifications of the best DQI circuit, verifying each
``dfth``           score a factorization ``(R, B, C, brot)`` in the official cost model and rank
``assemble``       pack the selected trio into ``submission.zip`` and verify it
``probe``          print the measured costs of every candidate (no optimisation)

The heavy lifting (simulation-based verification) is delegated to the official verifier CLIs via
``tools.local_verify.score_archive`` helpers, so no scoring arithmetic is duplicated here.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import time
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
VERIFIER_SRC = REPO_ROOT / "competition" / "verifier_src"
REF_COST = {
    "invsqrt": 2076774.233715282,
    "dqi": 24439463583672.93,
    "dfthcsos": 3355599588.3155365,
}
WORK = Path("work")


def log(msg: str) -> None:
    print(f"[{datetime.now(timezone.utc).strftime('%H:%M:%S')}] {msg}", flush=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def gm(costs: dict[str, float]) -> float:
    prod = 1.0
    for task, ref in REF_COST.items():
        cost = costs.get(task)
        if not cost or not math.isfinite(cost) or cost <= 0:
            return 0.0
        prod *= ref / cost
    return prod ** (1.0 / 3.0)


# ---------------------------------------------------------------------------
# Candidate discovery
# ---------------------------------------------------------------------------


@dataclass
class Candidate:
    task: str
    path: Path
    source: str
    sha256: str
    cost: float | None = None
    meta: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "task": self.task,
            "path": str(self.path),
            "source": self.source,
            "sha256": self.sha256,
            "cost": self.cost,
            "meta": self.meta,
        }


def _angle_family_ok(directory: Path) -> bool:
    files = sorted(directory.glob("angle_k_*"))
    if not files:
        return False
    if not (directory / "submission.npz").is_file():
        return False
    return True


def discover(root: Path = WORK / "candidates") -> dict[str, list[Candidate]]:
    """Find invsqrt / dqi / dfthcsos candidates below ``root`` (deduplicated by SHA-256)."""
    pool: dict[str, list[Candidate]] = {"invsqrt": [], "dqi": [], "dfthcsos": []}
    seen: dict[str, set[str]] = {k: set() for k in pool}
    if not root.is_dir():
        return pool
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        name = path.name.lower()
        rel = str(path.relative_to(root))
        source = rel.split(os.sep)[0]
        if name.endswith((".kmb", ".kmx")):
            parent = path.parent.name.lower()
            if "inv" in parent or name == "invsqrt.kmb":
                task = "invsqrt"
            elif "dqi" in parent or name == "dqi.kmb":
                task = "dqi"
            else:
                continue
            digest = sha256_file(path)
            if digest in seen[task]:
                continue
            seen[task].add(digest)
            pool[task].append(Candidate(task, path.resolve(), source, digest))
        elif name == "submission.npz" and _angle_family_ok(path.parent):
            family_sha = hashlib.sha256()
            family_sha.update(sha256_file(path).encode())
            for ap in sorted(path.parent.glob("angle_k_*")):
                family_sha.update(sha256_file(ap).encode())
            digest = family_sha.hexdigest()
            if digest in seen["dfthcsos"]:
                continue
            seen["dfthcsos"].add(digest)
            pool["dfthcsos"].append(Candidate("dfthcsos", path.parent.resolve(), source, digest))
    return pool


# ---------------------------------------------------------------------------
# Verifier invocation (official sources)
# ---------------------------------------------------------------------------


def _verifier_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([str(VERIFIER_SRC), env.get("PYTHONPATH", "")]).rstrip(os.pathsep)
    if extra:
        env.update(extra)
    return env


def run_json(cmd: Sequence[str], timeout: float, cwd: Path | None = None) -> dict[str, Any]:
    t0 = time.time()
    proc = subprocess.run(
        list(cmd),
        cwd=str(cwd) if cwd else None,
        env=_verifier_env(),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    payload = None
    decoder = json.JSONDecoder()
    for idx, ch in enumerate(proc.stdout):
        if ch != "{":
            continue
        try:
            obj, _ = decoder.raw_decode(proc.stdout[idx:])
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and "status" in obj:
            payload = obj
    result = {
        "rc": proc.returncode,
        "seconds": round(time.time() - t0, 2),
        "json": payload,
        "stderr_tail": proc.stderr[-1500:],
        "stdout_tail": proc.stdout[-1500:] if payload is None else None,
    }
    if payload is None:
        log(
            f"verifier produced no JSON (rc={proc.returncode}) for {' '.join(cmd[-3:])}: "
            f"stdout={proc.stdout[-300:]!r} stderr={proc.stderr[-300:]!r}"
        )
    return result


def verify_dqi(circuit: Path, *, shots: int, salt: str, timeout: float, extra: Sequence[str] = ()) -> dict[str, Any]:
    cmd = [
        sys.executable,
        str(VERIFIER_SRC / "dqi" / "verify_submission_dqi.py"),
        str(circuit),
        "--num-shots",
        str(shots),
        "--max-workers",
        str(max(1, (os.cpu_count() or 2))),
    ]
    if salt:
        cmd += ["--salt", salt]
    cmd += list(extra)
    return run_json(cmd, timeout=timeout)


def verify_invsqrt(circuit: Path, *, shots_per_x: int, salt: str, timeout: float) -> dict[str, Any]:
    cmd = [
        sys.executable,
        str(VERIFIER_SRC / "invsqrt" / "verify_submission_invsqrt.py"),
        str(circuit),
        "--shots-per-x",
        str(shots_per_x),
    ]
    if salt:
        cmd += ["--salt", salt]
    return run_json(cmd, timeout=timeout)


def verify_dfth(directory: Path, *, shots_per_address: int, salt: str, timeout: float, fcidump: Path | None) -> dict[str, Any]:
    cmd = [
        sys.executable,
        str(VERIFIER_SRC / "dfthcsos" / "verify.py"),
        str(directory),
        "--shots-per-address",
        str(shots_per_address),
    ]
    if salt:
        cmd += ["--salt", salt]
    if fcidump:
        cmd += ["--fcidump", str(fcidump)]
    return run_json(cmd, timeout=timeout, cwd=VERIFIER_SRC / "dfthcsos")


# ---------------------------------------------------------------------------
# dfthcsos: exact cost model search (no integrals needed)
# ---------------------------------------------------------------------------


def dfth_costs(R: int, B: int, C: int, brot: int, *, batch: int, angles_qubits: int, angles_toffoli: float) -> dict[str, Any]:
    sys.path.insert(0, str(VERIFIER_SRC))
    from dfthcsos.verify import heuristic_costs  # official

    heuristic = heuristic_costs(76, R, B, C, brot)
    # selection width for a submission with this (R, B)
    selection = math.ceil(math.log2(76 + R * B))
    angles_temporary = max(0, angles_qubits - selection - batch * brot)
    persistent = heuristic["persistent_qubits"] + batch * brot
    temporary = max(heuristic["temporary_qubits"], angles_temporary)
    t_total = heuristic["toffoli"] + angles_toffoli
    q_total = persistent + temporary
    return {
        "R": R,
        "B": B,
        "C": C,
        "brot": brot,
        "batch": batch,
        "selection_qubits": selection,
        "heuristic_toffoli": heuristic["toffoli"],
        "outer_state_prep_toffoli": heuristic["outer_state_prep_toffoli"],
        "inner_state_prep_toffoli": heuristic["inner_state_prep_toffoli"],
        "givens_rotations_toffoli": heuristic["givens_rotations_toffoli"],
        "heuristic_persistent_qubits": heuristic["persistent_qubits"],
        "heuristic_temporary_qubits": heuristic["temporary_qubits"],
        "angles_toffoli": angles_toffoli,
        "angles_qubits": angles_qubits,
        "angles_temporary_qubits": angles_temporary,
        "T_total": t_total,
        "Q_total": q_total,
        "volume": t_total * q_total,
    }


def dfth_search(*, batch: int, angles_qubits: int, angles_toffoli: float, top: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for R in range(2, 21):
        for B in range(8, 141):
            for C in range(8, 65):
                for brot in (8, 9, 10, 11, 12):
                    try:
                        rows.append(
                            dfth_costs(
                                R,
                                B,
                                C,
                                brot,
                                batch=batch,
                                angles_qubits=angles_qubits,
                                angles_toffoli=angles_toffoli,
                            )
                        )
                    except Exception:
                        continue
    rows.sort(key=lambda r: r["volume"])
    return rows[:top]


# ---------------------------------------------------------------------------
# Archive assembly
# ---------------------------------------------------------------------------


def assemble(invsqrt: Path, dqi: Path, dfth: Path, out_zip: Path) -> Path:
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zf.write(invsqrt, "invsqrt.kmb")
        zf.write(dqi, "dqi.kmb")
        for ap in sorted(dfth.glob("angle_k_*")):
            zf.write(ap, f"dfthcsos/{ap.name}")
        zf.write(dfth / "submission.npz", "dfthcsos/submission.npz")
    return out_zip


def score_archive(
    out_zip: Path,
    *,
    salts: Sequence[str],
    invsqrt_shots_per_x: int = 64,
    dqi_shots: int = 102400,
    dfth_shots: int = 64,
    timeout: float = 7200.0,
    fcidump: Path | None = None,
    workdir: Path = WORK / "score",
) -> dict[str, Any]:
    if workdir.exists():
        shutil.rmtree(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip) as zf:
        zf.extractall(workdir)
    per_salt: dict[str, Any] = {}
    worst = None
    all_pass = True
    for salt in salts:
        inv = verify_invsqrt(workdir / "invsqrt.kmb", shots_per_x=invsqrt_shots_per_x, salt=salt, timeout=timeout)
        dqi = verify_dqi(workdir / "dqi.kmb", shots=dqi_shots, salt=salt, timeout=timeout)
        dft = verify_dfth(workdir / "dfthcsos", shots_per_address=dfth_shots, salt=salt, timeout=timeout, fcidump=fcidump)
        costs = {}
        for task, res in (("invsqrt", inv), ("dqi", dqi), ("dfthcsos", dft)):
            payload = res.get("json") or {}
            if payload.get("status") == "PASS":
                costs[task] = float(payload["score"])
        score = gm(costs) if len(costs) == 3 else 0.0
        if len(costs) != 3:
            all_pass = False
        worst = score if worst is None else min(worst, score)
        per_salt[salt or "<empty>"] = {
            "gm": score,
            "costs": costs,
            "tasks": {
                "invsqrt": (inv.get("json") or {}),
                "dqi": (dqi.get("json") or {}),
                "dfthcsos": (dft.get("json") or {}),
            },
            "errors": {
                "invsqrt": (inv.get("json") or {}).get("error"),
                "dqi": (dqi.get("json") or {}).get("error"),
                "dfthcsos": (dft.get("json") or {}).get("error"),
            },
        }
        log(f"salt {salt!r}: gm={score:.5f} costs={costs}")
    return {
        "archive": str(out_zip),
        "sha256": sha256_file(out_zip),
        "bytes": out_zip.stat().st_size,
        "salts": list(salts),
        "all_salts_pass": all_pass,
        "worst_salt_gm": float(worst or 0.0),
        "per_salt": per_salt,
    }


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def cmd_discover(args: argparse.Namespace) -> int:
    pool = discover(Path(args.candidates))
    out = {task: [c.as_dict() for c in cands] for task, cands in pool.items()}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, indent=1))
    for task, cands in pool.items():
        log(f"{task}: {len(cands)} unique candidates")
        for c in cands[:12]:
            log(f"   {c.sha256[:12]} {c.path} ({c.source})")
    return 0


def cmd_dqi(args: argparse.Namespace) -> int:
    """Structural simplifications of the best DQI circuit, each verified by the official verifier."""
    sys.path.insert(0, str(REPO_ROOT / "src"))
    from vqcc.optimizers import binary_kmb_commute_cx, import_kickmix  # noqa: F401
    from vqcc.optimizers.dqi_opt import optimize_dqi_kmx_lines, stream_optimize_dqi_kmx_file

    candidates = [Path(p) for p in args.input]
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {}
    for cand in candidates:
        key = cand.stem + "_" + sha256_file(cand)[:8]
        entry: dict[str, Any] = {"input": str(cand), "variants": {}}
        base = verify_dqi(cand, shots=args.shots, salt="", timeout=args.timeout)
        entry["baseline"] = base.get("json")
        base_q = (base.get("json") or {}).get("num_qubits")
        base_t = (base.get("json") or {}).get("toffoli_count")
        entry["baseline_volume"] = (base_q**2 * base_t) if base_q and base_t else None
        if args.mode in ("kmx", "both"):
            kmx = out_dir / f"{key}.orig.kmx"
            cmd = [sys.executable, "-c", f"""
import kickmix as km
c = km.Circuit.from_file(r'{cand}')
c.to_file(r'{kmx}', format='kmx')
print(c.num_qubits)
"""]
            proc = subprocess.run(cmd, env=_verifier_env(), capture_output=True, text=True, check=False)
            if proc.returncode == 0 and kmx.is_file():
                lines = kmx.read_text().splitlines()
                opt_lines, info = optimize_dqi_kmx_lines(lines)
                kmx_opt = out_dir / f"{key}.opt.kmx"
                kmx_opt.write_text("\n".join(opt_lines) + "\n")
                kmb_opt = out_dir / f"{key}.opt.kmb"
                conv = subprocess.run(
                    [sys.executable, "-c", f"import kickmix as km; km.Circuit.from_file(r'{kmx_opt}', format='kmx').to_file(r'{kmb_opt}', format='kmb')"],
                    env=_verifier_env(),
                    capture_output=True,
                    text=True,
                    check=False,
                )
                entry["kmx_rewrite_info"] = info
                if conv.returncode == 0 and kmb_opt.is_file():
                    res = verify_dqi(kmb_opt, shots=args.shots, salt="", timeout=args.timeout)
                    entry["variants"]["kmx_cancel_compact"] = {"path": str(kmb_opt), "sha256": sha256_file(kmb_opt), "result": res.get("json")}
        if args.mode in ("stream", "both") and cand.stat().st_size <= args.max_stream_bytes:
            try:
                circ_kmx = out_dir / f"{key}.in.kmx"
                conv = subprocess.run(
                    [sys.executable, "-c", f"import kickmix as km; km.Circuit.from_file(r'{cand}').to_file(r'{circ_kmx}', format='kmx')"],
                    env=_verifier_env(),
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if conv.returncode == 0 and circ_kmx.is_file():
                    pass2 = out_dir / f"{key}.pass2.kmx"
                    info = stream_optimize_dqi_kmx_file(circ_kmx, pass2, window_size=64, unlink_input=True)
                    out_kmb = out_dir / f"{key}.stream.kmb"
                    conv2 = subprocess.run(
                        [sys.executable, "-c", f"import kickmix as km; km.Circuit.from_file(r'{pass2}', format='kmx').to_file(r'{out_kmb}', format='kmb')"],
                        env=_verifier_env(),
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    entry["stream_info"] = info
                    if conv2.returncode == 0 and out_kmb.is_file():
                        res = verify_dqi(out_kmb, shots=args.shots, salt="", timeout=args.timeout)
                        entry["variants"]["stream_compact"] = {"path": str(out_kmb), "sha256": sha256_file(out_kmb), "result": res.get("json")}
            except Exception as exc:  # pragma: no cover - defensive
                entry["stream_error"] = f"{type(exc).__name__}: {exc}"
        report[key] = entry
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(report, indent=1))
    return 0


def cmd_dfth(args: argparse.Namespace) -> int:
    if args.search:
        rows = dfth_search(
            batch=args.batch,
            angles_qubits=args.angles_qubits,
            angles_toffoli=args.angles_toffoli,
            top=args.top,
        )
    else:
        rows = [
            dfth_costs(
                args.R,
                args.B,
                args.C,
                args.brot,
                batch=args.batch,
                angles_qubits=args.angles_qubits,
                angles_toffoli=args.angles_toffoli,
            )
        ]
    payload = {
        "batch": args.batch,
        "angles_qubits": args.angles_qubits,
        "angles_toffoli": args.angles_toffoli,
        "configs": rows,
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(payload, indent=1))
    for row in rows[:10]:
        log(
            f"R={row['R']} B={row['B']} C={row['C']} brot={row['brot']} "
            f"T={row['T_total']} Q={row['Q_total']} volume={row['volume']:.4g}"
        )
    return 0


def cmd_assemble(args: argparse.Namespace) -> int:
    out_zip = Path(args.out_zip)
    assemble(Path(args.invsqrt), Path(args.dqi), Path(args.dfth), out_zip)
    log(f"wrote {out_zip} ({out_zip.stat().st_size} bytes)")
    if args.verify:
        salts = [s.strip() for s in args.salts.split(",")] if args.salts else [""]
        summary = score_archive(
            out_zip,
            salts=salts,
            invsqrt_shots_per_x=args.invsqrt_shots,
            dqi_shots=args.dqi_shots,
            dfth_shots=args.dfth_shots,
            timeout=args.timeout,
            fcidump=Path(args.fcidump) if args.fcidump else None,
        )
        Path(args.summary_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.summary_out).write_text(json.dumps(summary, indent=1))
        log(f"worst-salt GM: {summary['worst_salt_gm']:.5f} (all pass: {summary['all_salts_pass']})")
        return 0 if summary["all_salts_pass"] else 1
    return 0


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("discover")
    p.add_argument("--candidates", default=str(WORK / "candidates"))
    p.add_argument("--out", default="reports/candidates.json")
    p.set_defaults(func=cmd_discover)

    p = sub.add_parser("dqi")
    p.add_argument("--input", action="append", required=True)
    p.add_argument("--out-dir", default=str(WORK / "dqi_variants"))
    p.add_argument("--out", default="reports/dqi_variants.json")
    p.add_argument("--mode", choices=("kmx", "stream", "both"), default="both")
    p.add_argument("--shots", type=int, default=4096)
    p.add_argument("--max-stream-bytes", type=int, default=600 * 1024 * 1024)
    p.add_argument("--timeout", type=float, default=5400.0)
    p.set_defaults(func=cmd_dqi)

    p = sub.add_parser("dfth")
    p.add_argument("--R", type=int, default=9)
    p.add_argument("--B", type=int, default=127)
    p.add_argument("--C", type=int, default=45)
    p.add_argument("--brot", type=int, default=11)
    p.add_argument("--batch", type=int, default=15)
    p.add_argument("--angles-qubits", type=int, default=128)
    p.add_argument("--angles-toffoli", type=float, default=6448.0)
    p.add_argument("--search", action="store_true")
    p.add_argument("--top", type=int, default=50)
    p.add_argument("--out", default="reports/dfth_costs.json")
    p.set_defaults(func=cmd_dfth)

    p = sub.add_parser("assemble")
    p.add_argument("--invsqrt", required=True)
    p.add_argument("--dqi", required=True)
    p.add_argument("--dfth", required=True)
    p.add_argument("--out-zip", default="artifacts/submission.zip")
    p.add_argument("--verify", action="store_true")
    p.add_argument("--salts", default="")
    p.add_argument("--invsqrt-shots", type=int, default=64)
    p.add_argument("--dqi-shots", type=int, default=102400)
    p.add_argument("--dfth-shots", type=int, default=64)
    p.add_argument("--fcidump", default=None)
    p.add_argument("--summary-out", default="artifacts/verification_summary.json")
    p.add_argument("--timeout", type=float, default=7200.0)
    p.set_defaults(func=cmd_assemble)

    args = parser.parse_args(list(argv) if argv is not None else None)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
