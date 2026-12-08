"""Portfolio builder, optimizer orchestrator, multi-salt gate, and submission.zip packager."""

from __future__ import annotations

import argparse
import hashlib
import inspect
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import time
import traceback
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Sequence

from vqcc.optimizers import KickmixUnavailableError, import_kickmix
from vqcc.optimizers.dfthcsos_opt import list_angle_files, optimize_dfthcsos, purge_angle_files
from vqcc.optimizers.dqi_opt import optimize_dqi
from vqcc.optimizers.invsqrt_opt import optimize_invsqrt
from vqcc.verifier_runner import (
    DEFAULT_SALTS,
    DEFAULT_TOTAL_BUDGET_S,
    FAST_SALTS,
    VerifierPaths,
    VerifierRunner,
    compute_gm_score,
    compute_sha256,
    write_verification_summary,
)

_ANGLE_RE = re.compile(r"^angle_k_(\d+)\.(kmb|kmx)$")


class BuildSubmissionError(RuntimeError):
    """Raised when no valid portfolio passes verification or staging fails."""


@dataclass(frozen=True)
class CandidateItem:
    """Discovered candidate asset for one of the three tasks."""

    task: str
    path: Path
    source_label: str
    fingerprint: str
    extra: dict[str, Any] = field(default_factory=dict)


def _dfthcsos_fingerprint(directory: Path) -> str:
    h = hashlib.sha256()
    npz = directory / "submission.npz"
    if npz.is_file():
        h.update(b"npz:")
        h.update(compute_sha256(npz).encode("ascii"))
    for ap in list_angle_files(directory):
        h.update(f"|{ap.name}:".encode("ascii"))
        h.update(compute_sha256(ap).encode("ascii"))
    return h.hexdigest()


def discover_candidate_pool(
    work_dir: Path | str = ".",
    *,
    manifest_path: Path | str = "analysis/top10_manifest.json",
    extra_dirs: Sequence[Path | str] = (),
    include_sample_submission: bool = True,
) -> dict[str, list[CandidateItem]]:
    """Collect deduplicated invsqrt, dqi, and dfthcsos candidates from manifest and workspace."""
    root = Path(work_dir).resolve()
    pool: dict[str, list[CandidateItem]] = {"invsqrt": [], "dqi": [], "dfthcsos": []}
    seen: dict[str, set[str]] = {"invsqrt": set(), "dqi": set(), "dfthcsos": set()}

    def _add_invsqrt(p: Path, label: str) -> None:
        if not p.is_file():
            return
        fp = compute_sha256(p)
        if fp not in seen["invsqrt"]:
            seen["invsqrt"].add(fp)
            pool["invsqrt"].append(CandidateItem("invsqrt", p.resolve(), label, fp))

    def _add_dqi(p: Path, label: str) -> None:
        if not p.is_file():
            return
        fp = compute_sha256(p)
        if fp not in seen["dqi"]:
            seen["dqi"].add(fp)
            pool["dqi"].append(CandidateItem("dqi", p.resolve(), label, fp))

    def _add_dfth(d: Path, label: str) -> None:
        if not d.is_dir() or not (d / "submission.npz").is_file() or not list_angle_files(d):
            return
        fp = _dfthcsos_fingerprint(d)
        if fp not in seen["dfthcsos"]:
            seen["dfthcsos"].add(fp)
            pool["dfthcsos"].append(CandidateItem("dfthcsos", d.resolve(), label, fp))

    # 1. Manifest entries (ordered by rank)
    m_path = Path(manifest_path)
    if not m_path.is_absolute():
        m_path = root / m_path
    if m_path.is_file():
        manifest = json.loads(m_path.read_text(encoding="utf-8"))
        for entry in manifest.get("entries", []):
            ref = entry.get("ref") or f"rank_{entry.get('rank', '?')}"
            cands = entry.get("extracted_candidates", {})
            for item in cands.get("invsqrt", []):
                rel = item.get("path")
                if rel:
                    _add_invsqrt(root / rel, f"manifest:{ref}")
            for item in cands.get("dqi", []):
                rel = item.get("path")
                if rel:
                    _add_dqi(root / rel, f"manifest:{ref}")
            for item in cands.get("dfthcsos", []):
                rel = item.get("dir")
                if rel:
                    _add_dfth(root / rel, f"manifest:{ref}")

    # 2. Scan downloads/top10, downloads/datasets, downloads/aux_kernels, and extra_dirs
    scan_roots: list[tuple[Path, str]] = [
        (root / "downloads" / "top10", "downloads/top10"),
        (root / "downloads" / "datasets", "downloads/datasets"),
        (root / "downloads" / "aux_kernels", "downloads/aux_kernels"),
    ]
    for ed in extra_dirs:
        ep = Path(ed)
        if not ep.is_absolute():
            ep = root / ep
        scan_roots.append((ep, f"extra:{ep.name}"))

    for base_dir, prefix in scan_roots:
        if not base_dir.is_dir():
            continue
        for p in sorted(base_dir.rglob("*")):
            if not p.is_file():
                continue
            lname = p.name.lower()
            if lname.startswith("invsqrt") and lname.endswith((".kmb", ".kmx")):
                _add_invsqrt(p, f"{prefix}:{p.parent.name}")
            elif lname.startswith("dqi") and lname.endswith((".kmb", ".kmx")):
                _add_dqi(p, f"{prefix}:{p.parent.name}")
            elif lname == "submission.npz":
                _add_dfth(p.parent, f"{prefix}:{p.parent.name}")

    # 3. Competition sample_submission fallback
    if include_sample_submission:
        sample_dir = root / "downloads" / "competition" / "sample_submission"
        if sample_dir.is_dir():
            _add_invsqrt(sample_dir / "invsqrt.kmb", "sample_submission")
            _add_dqi(sample_dir / "dqi.kmb", "sample_submission")
            _add_dfth(sample_dir / "dfthcsos", "sample_submission")

    return pool


def _stage_circuit_as_kmb(src: Path, dst: Path, kickmix_dir: Path | str | None = None) -> None:
    """Copy a .kmb file directly, or convert a .kmx circuit to .kmb binary via kickmix."""
    if src.suffix.lower() != ".kmx":
        shutil.copy2(src, dst)
        return
    try:
        km = import_kickmix(kickmix_dir)
    except KickmixUnavailableError as exc:
        raise BuildSubmissionError(
            f"Cannot convert {src.name} (.kmx) to binary .kmb without kickmix: {exc}"
        ) from exc
    circ = km.Circuit.from_file(str(src), format="kmx")
    circ.to_file(str(dst), format="kmb")


def stage_submission_dir(
    staging_dir: Path | str,
    *,
    invsqrt_path: Path | str,
    dqi_path: Path | str,
    dfthcsos_dir: Path | str,
    kickmix_dir: Path | str | None = None,
) -> Path:
    """Stage validated components cleanly into `staging_dir` (purging stale angle_k_*)."""
    stage = Path(staging_dir).resolve()
    dft_dst = stage / "dfthcsos"
    stage.mkdir(parents=True, exist_ok=True)
    dft_dst.mkdir(parents=True, exist_ok=True)

    # Mandatory hygiene: purge any stale angle_k_* files before writing candidate family
    purge_angle_files(dft_dst)
    npz_dst = dft_dst / "submission.npz"
    if npz_dst.exists():
        npz_dst.unlink()

    inv_src = Path(invsqrt_path).resolve()
    dqi_src = Path(dqi_path).resolve()
    dft_src = Path(dfthcsos_dir).resolve()

    if not inv_src.is_file():
        raise FileNotFoundError(f"Missing invsqrt circuit: {inv_src}")
    if not dqi_src.is_file():
        raise FileNotFoundError(f"Missing dqi circuit: {dqi_src}")
    if not (dft_src / "submission.npz").is_file():
        raise FileNotFoundError(f"Missing dfthcsos/submission.npz in {dft_src}")

    angles = list_angle_files(dft_src)
    if not angles:
        raise BuildSubmissionError(f"No angle_k_* files found in {dft_src}")
    expected_indices = list(range(len(angles)))
    actual_indices = [int(_ANGLE_RE.match(p.name).group(1)) for p in angles]  # type: ignore[union-attr]
    if actual_indices != expected_indices:
        raise BuildSubmissionError(
            f"Non-contiguous angle_k_* indices in {dft_src}: {actual_indices}"
        )

    _stage_circuit_as_kmb(inv_src, stage / "invsqrt.kmb", kickmix_dir=kickmix_dir)
    _stage_circuit_as_kmb(dqi_src, stage / "dqi.kmb", kickmix_dir=kickmix_dir)
    shutil.copy2(dft_src / "submission.npz", npz_dst)
    for ap in angles:
        shutil.copy2(ap, dft_dst / ap.name)

    return stage


def pack_submission_zip(staging_dir: Path | str, out_zip: Path | str) -> Path:
    """Pack clean `staging_dir` into `out_zip` atomically and verify archive contents."""
    stage = Path(staging_dir).resolve()
    dest = Path(out_zip).resolve()
    dest.parent.mkdir(parents=True, exist_ok=True)

    inv = stage / "invsqrt.kmb"
    dqi = stage / "dqi.kmb"
    dft_dir = stage / "dfthcsos"
    npz = dft_dir / "submission.npz"
    angles = list_angle_files(dft_dir)

    if not inv.is_file() or not dqi.is_file() or not npz.is_file() or not angles:
        raise BuildSubmissionError(f"Staging directory {stage} is incomplete.")

    members: list[tuple[Path, str]] = [
        (inv, "invsqrt.kmb"),
        (dqi, "dqi.kmb"),
        *[(ap, f"dfthcsos/{ap.name}") for ap in angles],
        (npz, "dfthcsos/submission.npz"),
    ]

    tmp_zip = dest.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for src_p, arcname in members:
            zf.write(src_p, arcname=arcname)

    with zipfile.ZipFile(tmp_zip, "r") as zf:
        if zf.testzip() is not None:
            tmp_zip.unlink(missing_ok=True)
            raise BuildSubmissionError("Created submission.zip failed CRC integrity check")
        names = set(zf.namelist())
        expected = {arc for _, arc in members}
        if names != expected:
            tmp_zip.unlink(missing_ok=True)
            raise BuildSubmissionError(
                f"submission.zip member mismatch: expected {sorted(expected)}, got {sorted(names)}"
            )

    os.replace(tmp_zip, dest)
    return dest


def _invoke_optimizer(fn: Any, *args: Any, **kwargs: Any) -> Any:
    """Call an optimizer passing only supported optional keyword arguments."""
    sig = inspect.signature(fn)
    accepts_var_kw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())
    filtered = kwargs if accepts_var_kw else {k: v for k, v in kwargs.items() if k in sig.parameters}
    return fn(*args, **filtered)


def _select_best_joint_portfolio(
    candidates_by_task: dict[str, list[tuple[CandidateItem, dict[str, dict[str, Any]]]]],
    salts: Sequence[str],
) -> tuple[dict[str, CandidateItem] | None, dict[str, Any]]:
    """Choose the candidate triple that maximizes the minimum geometric-mean score.

    Each task candidate carries verifier results keyed by salt. Selecting the
    individually best worst-cost candidate for each task is not necessarily
    optimal: one candidate can be relatively better on one salt while another
    task's candidate compensates on that same salt. Enumerate the verified
    Cartesian product and optimize the actual portfolio objective instead.
    """
    tasks = ("invsqrt", "dqi", "dfthcsos")
    salt_list = list(salts) or [""]
    options = [candidates_by_task.get(task, []) for task in tasks]
    valid_counts = {task: len(options[idx]) for idx, task in enumerate(tasks)}
    total_combinations = 1
    for task_options in options:
        total_combinations *= len(task_options)

    diagnostics: dict[str, Any] = {
        "strategy": "maximize worst-salt geometric mean, then default-salt score",
        "salts": salt_list,
        "valid_candidate_counts": valid_counts,
        "combinations_scored": 0,
        "total_combinations": total_combinations,
        "selected_worst_salt_gm_score": None,
        "selected_default_salt_gm_score": None,
    }
    if any(not task_options for task_options in options):
        diagnostics["selection_status"] = "incomplete_candidate_pool"
        return None, diagnostics

    default_salt = "" if "" in salt_list else salt_list[0]
    best_key: tuple[float, float] | None = None
    best_portfolio: dict[str, CandidateItem] | None = None

    for combination in itertools.product(*options):
        per_salt_gm: dict[str, float] = {}
        valid = True
        for salt in salt_list:
            costs: dict[str, float] = {}
            for task, (_candidate, by_salt) in zip(tasks, combination):
                result = by_salt.get(salt)
                if not isinstance(result, dict) or str(result.get("status", "")).upper() != "PASS":
                    valid = False
                    break
                cost = result.get("cost")
                if cost is None:
                    valid = False
                    break
                costs[task] = float(cost)
            if not valid:
                break
            score = compute_gm_score(costs)
            if score <= 0.0:
                valid = False
                break
            per_salt_gm[salt] = score

        if not valid or len(per_salt_gm) != len(salt_list):
            continue

        diagnostics["combinations_scored"] += 1
        worst_score = min(per_salt_gm.values())
        default_score = per_salt_gm[default_salt]
        key = (worst_score, default_score)
        if best_key is None or key > best_key:
            best_key = key
            best_portfolio = {
                task: candidate
                for task, (candidate, _results) in zip(tasks, combination)
            }

    if best_key is None or best_portfolio is None:
        diagnostics["selection_status"] = "no_all-salt-passing-portfolio"
        return None, diagnostics

    diagnostics.update(
        {
            "selection_status": "selected",
            "selected_worst_salt_gm_score": best_key[0],
            "selected_default_salt_gm_score": best_key[1],
        }
    )
    return best_portfolio, diagnostics


# --------------------------------------------------------------------------- #
# Candidate seeding from a verified Release archive
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class SeededArchive:
    """A previously verified `submission.zip` exploded into a candidate pool."""

    tag: str
    sha256: str
    directory: Path
    members: dict[str, str]


def unpack_verified_archive(
    zip_path: Path | str, target_dir: Path | str
) -> dict[str, str]:
    """Explode a `submission.zip` into `target_dir`, rejecting unsafe members.

    Returns a mapping of logical component -> extracted path. Only the 18 members
    the competition accepts are extracted (`invsqrt.kmb|kmx`, `dqi.kmb|kmx`,
    `dfthcsos/angle_k_*.kmb|kmx`, `dfthcsos/submission.npz`).
    """
    src = Path(zip_path)
    dest = Path(target_dir)
    dest.mkdir(parents=True, exist_ok=True)
    members: dict[str, str] = {}
    with zipfile.ZipFile(src, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            name = info.filename
            if name.startswith("/") or ".." in Path(name).parts:
                raise BuildSubmissionError(f"{src}: unsafe archive member {name!r}")
            base = Path(name).name
            parent = Path(name).parent.name
            if base in {"invsqrt.kmb", "invsqrt.kmx"}:
                target = dest / base
                members["invsqrt"] = str(target)
            elif base in {"dqi.kmb", "dqi.kmx"}:
                target = dest / base
                members["dqi"] = str(target)
            elif parent == "dfthcsos" and base == "submission.npz":
                target = dest / "dfthcsos" / base
                members["dfthcsos_npz"] = str(target)
            elif parent == "dfthcsos" and _ANGLE_RE.match(base):
                target = dest / "dfthcsos" / base
                members[f"angle:{base}"] = str(target)
            else:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info, "r") as fh, target.open("wb") as out:
                shutil.copyfileobj(fh, out, length=1 << 20)
    missing = [
        key
        for key in ("invsqrt", "dqi", "dfthcsos_npz")
        if key not in members
    ]
    if missing or not any(k.startswith("angle:") for k in members):
        raise BuildSubmissionError(
            f"{src}: archive is not a complete submission (missing {missing or 'angle_k_*'})"
        )
    return members


def seed_pool_from_releases(
    work_dir: Path | str = ".",
    *,
    extra_dirs: Sequence[Path | str] = (),
    max_archives: int = 3,
    release_lister: Callable[[], Sequence[dict[str, Any]]] | None = None,
    release_downloader: Callable[[str, str, Path], Path] | None = None,
) -> list[SeededArchive]:
    """Explode the **best** verified Release archives into a candidate directory.

    Rationale: a build whose Kaggle harvest is rate-limited (HTTP 429) loses the
    `dfthcsos` candidate entirely and silently falls back to
    `sample_submission`, which costs two thirds of the score
    (`GM 14.11` instead of `33.63`; measured in run `47983647596`). The monotonic
    gate rejects that archive, but the run still burns 3.5 hours. Seeding the pool
    from verified Releases makes the build degrade to "re-verify the incumbent"
    instead of "score one third".

    Candidates are ranked by the `worst_salt_gm_score` recorded in their
    `verification_summary.json` — *not* by recency, because research Releases such as
    `solve-*` are newer but score `28.27` while `candidate-dec6310efcbc` scores
    `33.62502`. Releases without a readable summary are skipped. Only the top
    `max_archives` are downloaded (each is ~150 MB).
    """
    root = Path(work_dir).resolve()
    lister = release_lister or _default_release_lister
    downloader = release_downloader or _default_release_downloader
    try:
        releases = list(lister())
    except Exception as exc:  # noqa: BLE001 - never fail the build on this
        raise BuildSubmissionError(f"cannot list releases for seeding: {exc}") from exc

    scratch = root / "artifacts" / "_seed_rank"
    ranked: list[tuple[float, str, Path]] = []
    for release in releases:
        if release.get("draft"):
            continue
        names = {a.get("name") for a in (release.get("assets") or [])}
        if "submission.zip" not in names or "verification_summary.json" not in names:
            continue
        tag = str(release.get("tag_name") or "")
        if not tag:
            continue
        try:
            summary_path = downloader(tag, "verification_summary.json", scratch / tag)
            payload = json.loads(Path(summary_path).read_text(encoding="utf-8"))
            score = float(payload.get("worst_salt_gm_score") or 0.0)
            if payload.get("all_salts_pass") is not True or score <= 0.0:
                print(f"seed: release {tag} did not pass all salts; skipping")
                continue
        except Exception as exc:  # noqa: BLE001 - a bad release must not stop the build
            print(f"seed: release {tag} has no readable summary ({type(exc).__name__}); skipping")
            continue
        ranked.append((score, tag, scratch / tag))

    ranked.sort(key=lambda item: (-item[0], item[1]))
    seeded: list[SeededArchive] = []
    seed_root = root / "downloads" / "seeded_releases"
    try:
        for score, tag, download_dir in ranked:
            if len(seeded) >= int(max_archives):
                break
            try:
                archive = downloader(tag, "submission.zip", download_dir)
                digest = compute_sha256(archive)
                members = unpack_verified_archive(archive, seed_root / tag)
            except Exception as exc:  # noqa: BLE001
                print(f"seed: skipping release {tag}: {type(exc).__name__}: {exc}")
                continue
            print(f"seed: release {tag} (verified worst-salt GM {score:.5f}) -> {seed_root / tag}")
            seeded.append(
                SeededArchive(tag=tag, sha256=digest, directory=seed_root / tag, members=members)
            )
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    return seeded


def _default_release_lister() -> Sequence[dict[str, Any]]:
    """Newest-first Releases via the `gh` CLI (present on every Actions runner)."""
    import subprocess

    out = subprocess.check_output(
        [
            "gh",
            "api",
            "repos/{owner}/{repo}/releases?per_page=60",
            "--jq",
            "[.[] | {tag_name, draft, assets: [.assets[] | {name}]}]",
        ],
        text=True,
    )
    payload = json.loads(out)
    if not isinstance(payload, list):
        raise ValueError("release listing is not a list")
    # The API returns newest first; keep that order but make it explicit.
    return list(payload)


def _default_release_downloader(tag: str, asset: str, directory: Path) -> Path:
    import subprocess

    directory.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["gh", "release", "download", tag, "--pattern", asset, "--dir", str(directory), "--clobber"],
        check=True,
    )
    result = directory / asset
    if not result.is_file():
        raise BuildSubmissionError(f"{tag}: missing downloaded {asset}")
    return result


def build_and_verify_submission(
    work_dir: Path | str = ".",
    *,
    manifest_path: Path | str = "analysis/top10_manifest.json",
    extra_dirs: Sequence[Path | str] = (),
    out_zip: Path | str = "artifacts/submission.zip",
    summary_out: Path | str = "artifacts/verification_summary.json",
    verifier_runner: VerifierRunner | None = None,
    salts: Sequence[str] = DEFAULT_SALTS,
    run_optimizers: bool = True,
    total_budget_s: float = DEFAULT_TOTAL_BUDGET_S,
    stage_a_shots_x: int | None = None,
    stage_a_dqi_shots: int | None = None,
    stage_a_dfth_shots: int | None = None,
    incumbent_worst_salt_gm: float | None = None,
    min_gm_margin: float = 0.0,
    seed_releases: bool = True,
    seed_max_releases: int = 3,
    release_lister: Callable[[], Sequence[dict[str, Any]]] | None = None,
    release_downloader: Callable[[str, str, Path], Path] | None = None,
) -> dict[str, Any]:
    """Run full candidate screening, optimization, multi-salt verification, and zip packing.

    ``incumbent_worst_salt_gm`` is a hard monotonic floor: an archive whose verified
    worst-salt GM does not beat it (by ``min_gm_margin``) is *not* published as the
    build output. The verified-but-rejected summary is still written with
    ``monotonic_gate.passed = false`` so the failure is visible, and the function
    returns that summary instead of overwriting ``out_zip`` with a regression.
    """
    if stage_a_shots_x is not None and (stage_a_shots_x <= 0 or stage_a_shots_x % 64 != 0):
        raise ValueError(
            f"stage_a_shots_x must be a positive multiple of 64 (official invsqrt batch_size=256 divides 3133452*64), got {stage_a_shots_x}"
        )
    if stage_a_dqi_shots is not None and (stage_a_dqi_shots <= 0 or stage_a_dqi_shots % 256 != 0):
        raise ValueError(
            f"stage_a_dqi_shots must be a positive multiple of 256 (official dqi batch_size=256), got {stage_a_dqi_shots}"
        )
    if stage_a_dfth_shots is not None and stage_a_dfth_shots <= 0:
        raise ValueError(f"stage_a_dfth_shots must be positive, got {stage_a_dfth_shots}")

    t_start = time.monotonic()
    root = Path(work_dir).resolve()
    runner = verifier_runner or VerifierRunner(
        paths=VerifierPaths.discover(root), work_dir=root
    )

    pool = discover_candidate_pool(
        root, manifest_path=manifest_path, extra_dirs=extra_dirs, include_sample_submission=True
    )

    # If the Kaggle harvest was rate-limited (HTTP 429) the pool can be missing a
    # whole task, and the builder then silently falls back to `sample_submission`
    # -- which costs two thirds of the score (GM 14.11 instead of 33.63). Seed the
    # pool from the newest verified Releases first so that a degraded harvest
    # degrades to "re-verify and re-optimise the incumbent frontier" instead.
    missing_tasks = [t for t in ("invsqrt", "dqi", "dfthcsos") if not pool[t]]
    non_sample = {
        t: [c for c in pool[t] if c.source_label != "sample_submission"]
        for t in ("invsqrt", "dqi", "dfthcsos")
    }
    if seed_releases and (
        missing_tasks or any(not non_sample[t] for t in ("invsqrt", "dqi", "dfthcsos"))
    ):
        try:
            seeded = seed_pool_from_releases(
                root,
                max_archives=seed_max_releases,
                release_lister=release_lister,
                release_downloader=release_downloader,
            )
        except BuildSubmissionError as exc:
            seeded = []
            print(f"seed: release seeding unavailable: {exc}")
        if seeded:
            seed_dirs = [str(s.directory) for s in seeded]
            print(
                "seed: added "
                + ", ".join(f"{s.tag}({s.sha256[:12]})" for s in seeded)
                + " to the candidate pool"
            )
            pool = discover_candidate_pool(
                root,
                manifest_path=manifest_path,
                extra_dirs=[*extra_dirs, *seed_dirs],
                include_sample_submission=True,
            )
        else:
            print("seed: no verified Release archive was available to seed from")

    for task in ("invsqrt", "dqi", "dfthcsos"):
        if not pool[task]:
            raise BuildSubmissionError(
                f"No candidates discovered for task '{task}'. Check downloads/top10 or downloads/competition/sample_submission."
            )

    # Ensure top-10 / extra candidates are always evaluated before sample_submission fallback
    ordered_pool: dict[str, list[CandidateItem]] = {
        task: [c for c in pool[task] if c.source_label != "sample_submission"]
        + [c for c in pool[task] if c.source_label == "sample_submission"]
        for task in ("invsqrt", "dqi", "dfthcsos")
    }

    work_build = root / "artifacts" / "_build_work"
    if work_build.exists():
        shutil.rmtree(work_build)
    work_build.mkdir(parents=True, exist_ok=True)

    # 1. Stage A pre-screening on default salt "" with budget enforcement & full-shot caching
    ranked: dict[str, list[tuple[float, CandidateItem]]] = {
        "invsqrt": [],
        "dqi": [],
        "dfthcsos": [],
    }
    full_shot_cache: dict[tuple[str, str, str, bool], dict[str, Any]] = {}
    stage_a_budget = total_budget_s * 0.35

    for cand in ordered_pool["invsqrt"]:
        if cand.source_label == "sample_submission" and ranked["invsqrt"]:
            continue
        if ranked["invsqrt"] and (time.monotonic() - t_start) >= stage_a_budget:
            break
        res = runner.verify_invsqrt(cand.path, salt="", shots_per_x=stage_a_shots_x)
        if stage_a_shots_x in (None, 64):
            full_shot_cache[("invsqrt", cand.fingerprint, "", True)] = res
        if res["status"] == "PASS" and res["cost"] is not None:
            ranked["invsqrt"].append((float(res["cost"]), cand))

    for cand in ordered_pool["dqi"]:
        if cand.source_label == "sample_submission" and ranked["dqi"]:
            continue
        if ranked["dqi"] and (time.monotonic() - t_start) >= stage_a_budget:
            break
        res = runner.verify_dqi(
            cand.path,
            salt="",
            num_shots=stage_a_dqi_shots,
            require_zero_failures=True,
        )
        if stage_a_dqi_shots is None:
            full_shot_cache[("dqi", cand.fingerprint, "", True)] = res
        if res["status"] == "PASS" and res["cost"] is not None:
            ranked["dqi"].append((float(res["cost"]), cand))

    for cand in ordered_pool["dfthcsos"]:
        if cand.source_label == "sample_submission" and ranked["dfthcsos"]:
            continue
        if ranked["dfthcsos"] and (time.monotonic() - t_start) >= stage_a_budget:
            break
        res = runner.verify_dfthcsos(
            cand.path,
            salt="",
            shots_per_address=stage_a_dfth_shots,
            strict_margins=True,
        )
        if stage_a_dfth_shots is None:
            full_shot_cache[("dfthcsos", cand.fingerprint, "", True)] = res
        if res["status"] == "PASS" and res["cost"] is not None:
            ranked["dfthcsos"].append((float(res["cost"]), cand))

    # If strict zero-failure or strict margin filtered out every DQI/dfthcsos candidate in Stage A,
    # fall back to unfiltered PASS so we always evaluate the pool cleanly in Stage B.
    if not ranked["dqi"]:
        for cand in ordered_pool["dqi"]:
            if cand.source_label == "sample_submission" and ranked["dqi"]:
                continue
            res = runner.verify_dqi(
                cand.path, salt="", num_shots=stage_a_dqi_shots, require_zero_failures=False
            )
            if res["status"] == "PASS" and res["cost"] is not None:
                ranked["dqi"].append((float(res["cost"]), cand))
    if not ranked["dfthcsos"]:
        for cand in ordered_pool["dfthcsos"]:
            if cand.source_label == "sample_submission" and ranked["dfthcsos"]:
                continue
            res = runner.verify_dfthcsos(
                cand.path, salt="", shots_per_address=stage_a_dfth_shots, strict_margins=False
            )
            if res["status"] == "PASS" and res["cost"] is not None:
                ranked["dfthcsos"].append((float(res["cost"]), cand))

    for task in ("invsqrt", "dqi", "dfthcsos"):
        ranked[task].sort(key=lambda item: item[0])
        if not ranked[task]:
            raise BuildSubmissionError(f"All candidates failed Stage A verification for task '{task}'.")

    # 2. Run optimizers on the top candidate per task (when enabled and within budget)
    reserve_final_verify_s = min(5400.0, 0.35 * total_budget_s)
    slack_s = min(600.0, 0.10 * total_budget_s)
    opt_candidates: dict[str, list[CandidateItem]] = {
        task: [c for _, c in ranked[task]] for task in ("invsqrt", "dqi", "dfthcsos")
    }
    optimizer_diagnostics: dict[str, dict[str, Any]] = {}

    if run_optimizers:
        opt_dir = work_build / "optimized"
        opt_dir.mkdir(parents=True, exist_ok=True)
        opt_win = max(
            0.0,
            (total_budget_s - reserve_final_verify_s) - (time.monotonic() - t_start) - slack_s,
        )

        task_specs: list[tuple[str, float, float]] = [
            ("invsqrt", 2400.0, 0.30),
            ("dfthcsos", 3000.0, 0.40),
            ("dqi", 2400.0, 0.30),
        ]

        for task, cap_s, weight in task_specs:
            base_cost, top_cand = ranked[task][0]
            remaining_win = max(
                0.0,
                (total_budget_s - reserve_final_verify_s) - (time.monotonic() - t_start) - slack_s,
            )
            max_seconds = min(cap_s, weight * opt_win, remaining_win)
            if opt_win <= 1.0 or max_seconds <= 1.0 or (total_budget_s >= 600.0 and max_seconds < 30.0):
                optimizer_diagnostics[task] = {
                    "status": "skipped_budget",
                    "improved": False,
                    "baseline_cost": base_cost,
                    "optimized_cost": None,
                    "elapsed_s": 0.0,
                    "error": None,
                    "metrics": {},
                }
                continue

            t_opt = time.monotonic()
            try:
                if task == "invsqrt":
                    out_p = opt_dir / "invsqrt.kmb"
                    opt_res = _invoke_optimizer(
                        optimize_invsqrt,
                        top_cand.path,
                        out_p,
                        verifier_runner=runner,
                        kickmix_dir=runner.paths.kickmix_dir,
                        verifiers_dir=runner.paths.verifiers_dir,
                        verify_salts=salts[:2] if len(salts) >= 2 else salts,
                        max_seconds=max_seconds,
                        baseline_cost=base_cost if stage_a_shots_x in (None, 64) else None,
                        full_shot_cache=full_shot_cache,
                    )
                    artifact_ok = bool(opt_res.improved and out_p.is_file())
                    if artifact_ok:
                        opt_candidates["invsqrt"].insert(
                            0,
                            CandidateItem(
                                "invsqrt",
                                out_p,
                                f"optimized({top_cand.source_label})",
                                compute_sha256(out_p),
                            ),
                        )
                elif task == "dfthcsos":
                    out_p = opt_dir / "dfthcsos"
                    opt_res = _invoke_optimizer(
                        optimize_dfthcsos,
                        top_cand.path,
                        out_p,
                        verifier_runner=runner,
                        kickmix_dir=runner.paths.kickmix_dir,
                        verifiers_dir=runner.paths.verifiers_dir,
                        verify_salts=FAST_SALTS,
                        max_seconds=max_seconds,
                        baseline_cost=base_cost if stage_a_dfth_shots is None else None,
                    )
                    artifact_ok = bool(opt_res.improved and (out_p / "submission.npz").is_file())
                    if artifact_ok:
                        opt_candidates["dfthcsos"].insert(
                            0,
                            CandidateItem(
                                "dfthcsos",
                                out_p,
                                f"optimized({top_cand.source_label})",
                                _dfthcsos_fingerprint(out_p),
                            ),
                        )
                else:
                    out_p = opt_dir / "dqi.kmb"
                    opt_res = _invoke_optimizer(
                        optimize_dqi,
                        top_cand.path,
                        out_p,
                        verifier_runner=runner,
                        kickmix_dir=runner.paths.kickmix_dir,
                        verify_salts=salts,
                        max_seconds=max_seconds,
                        baseline_cost=base_cost if stage_a_dqi_shots is None else None,
                        full_shot_cache=full_shot_cache,
                    )
                    artifact_ok = bool(opt_res.improved and out_p.is_file())
                    if artifact_ok:
                        opt_candidates["dqi"].insert(
                            0,
                            CandidateItem(
                                "dqi",
                                out_p,
                                f"optimized({top_cand.source_label})",
                                compute_sha256(out_p),
                            ),
                        )

                optimizer_diagnostics[task] = {
                    "status": "ok" if artifact_ok else "no_improvement",
                    "improved": artifact_ok,
                    "baseline_cost": opt_res.baseline_cost if opt_res.baseline_cost is not None else base_cost,
                    "optimized_cost": opt_res.optimized_cost,
                    "elapsed_s": round(time.monotonic() - t_opt, 3),
                    "error": None,
                    "metrics": opt_res.metrics if isinstance(opt_res.metrics, dict) else {},
                }
            except Exception as exc:
                tb = traceback.format_exc()
                print(f"[{task}] optimizer error:\n{tb}", file=sys.stderr)
                optimizer_diagnostics[task] = {
                    "status": "error",
                    "improved": False,
                    "baseline_cost": base_cost,
                    "optimized_cost": None,
                    "elapsed_s": round(time.monotonic() - t_opt, 3),
                    "error": str(exc),
                    "metrics": {},
                }

    # 3. Stage B multi-salt screening, then jointly optimize the portfolio's worst-salt GM.
    salt_list = list(salts) if salts else [""]
    stage_b_candidates: dict[
        str, list[tuple[CandidateItem, dict[str, dict[str, Any]]]]
    ] = {task: [] for task in ("invsqrt", "dqi", "dfthcsos")}
    stage_b_deadline = total_budget_s - reserve_final_verify_s

    for task in ("invsqrt", "dqi", "dfthcsos"):
        for cand in opt_candidates[task]:
            if (time.monotonic() - t_start) >= stage_b_deadline and stage_b_candidates[task]:
                break
            candidate_results: dict[str, dict[str, Any]] = {}
            all_pass = True
            for salt in salt_list:
                cache_key = (task, cand.fingerprint, salt, True)
                if cache_key in full_shot_cache:
                    result = full_shot_cache[cache_key]
                else:
                    if task == "invsqrt":
                        result = runner.verify_invsqrt(cand.path, salt=salt)
                    elif task == "dqi":
                        result = runner.verify_dqi(cand.path, salt=salt, require_zero_failures=True)
                    else:
                        result = runner.verify_dfthcsos(cand.path, salt=salt, strict_margins=True)
                    full_shot_cache[cache_key] = result
                if result["status"] != "PASS" or result["cost"] is None:
                    all_pass = False
                    break
                candidate_results[salt] = result
            if all_pass:
                stage_b_candidates[task].append((cand, candidate_results))

    selected, selection_diagnostics = _select_best_joint_portfolio(stage_b_candidates, salt_list)
    if selected is None:
        # If no complete all-salt portfolio exists, retain the best all-salt candidate
        # per task where possible; the exact packed-archive verification below records
        # the failure reason for any task that has no robust candidate.
        selected = {}
        for task in ("invsqrt", "dqi", "dfthcsos"):
            if stage_b_candidates[task]:
                selected[task] = min(
                    stage_b_candidates[task],
                    key=lambda item: max(float(item[1][salt]["cost"]) for salt in salt_list),
                )[0]
            else:
                selected[task] = opt_candidates[task][0]

    # 4. Stage & pack final submission.zip
    staging_dir = work_build / "staged_submission"
    stage_submission_dir(
        staging_dir,
        invsqrt_path=selected["invsqrt"].path,
        dqi_path=selected["dqi"].path,
        dfthcsos_dir=selected["dfthcsos"].path,
        kickmix_dir=runner.paths.kickmix_dir,
    )

    out_zip_p = Path(out_zip)
    if not out_zip_p.is_absolute():
        out_zip_p = root / out_zip_p
    pack_submission_zip(staging_dir, out_zip_p)

    # 5. Re-verify the exact packed submission.zip across all Stage B salts
    remaining_budget = max(60.0, total_budget_s - (time.monotonic() - t_start))
    provenance = {
        task: f"{item.source_label} ({item.fingerprint[:12]})"
        for task, item in selected.items()
    }
    try:
        rel_zip = out_zip_p.relative_to(root).as_posix()
    except ValueError:
        rel_zip = str(out_zip_p)

    summary = runner.verify_submission_zip(
        out_zip_p,
        salts=salt_list,
        stage="B",
        total_budget_s=remaining_budget,
        strict_margins=True,
        require_dqi_zero_failures=True,
        candidate_provenance=provenance,
        display_zip_path=rel_zip,
    )
    summary["optimizer_diagnostics"] = optimizer_diagnostics
    summary["portfolio_selection"] = selection_diagnostics

    # 6. Hard monotonic publication gate.
    gate: dict[str, Any] = {"incumbent_worst_salt_gm": incumbent_worst_salt_gm,
                            "min_gm_margin": float(min_gm_margin),
                            "candidate_worst_salt_gm": summary.get("worst_salt_gm_score"),
                            "passed": True}
    summary["published"] = bool(summary.get("all_salts_pass"))
    if incumbent_worst_salt_gm is not None:
        candidate_gm = float(summary.get("worst_salt_gm_score") or 0.0)
        required = float(incumbent_worst_salt_gm) + float(min_gm_margin)
        if not summary.get("all_salts_pass") or candidate_gm <= required:
            gate["passed"] = False
            gate["required_worst_salt_gm"] = required
            summary["monotonic_gate"] = gate
            summary["published"] = False
            rejected_zip = out_zip_p.with_name(out_zip_p.name + ".rejected")
            if out_zip_p.is_file():
                os.replace(out_zip_p, rejected_zip)
            summary["rejected_archive"] = str(rejected_zip)
            print(
                f"[gate] REJECTED archive {out_zip_p.name}: worst-salt GM {candidate_gm:.5f} "
                f"does not beat incumbent {float(incumbent_worst_salt_gm):.5f}"
                f" (+{float(min_gm_margin):.5f}); see {rejected_zip}",
                file=sys.stderr,
            )
    summary["monotonic_gate"] = gate

    summary_out_p = Path(summary_out)
    if not summary_out_p.is_absolute():
        summary_out_p = root / summary_out_p
    write_verification_summary(summary, summary_out_p)
    return summary


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="VQCC portfolio builder and submission packager")
    parser.add_argument("--work-dir", default=".", help="Repository root directory")
    parser.add_argument("--manifest", default="analysis/top10_manifest.json", help="Top-10 manifest JSON")
    parser.add_argument(
        "--extra-dir",
        action="append",
        default=[],
        help="Optional extra directory containing candidate circuits",
    )
    parser.add_argument("--out-zip", default="artifacts/submission.zip", help="Output submission.zip path")
    parser.add_argument(
        "--summary-out",
        default="artifacts/verification_summary.json",
        help="Output verification_summary.json path",
    )
    parser.add_argument(
        "--salts",
        default=",".join(DEFAULT_SALTS),
        help="Comma-separated Stage B salts",
    )
    parser.add_argument("--no-optimize", action="store_true", help="Skip optimizer passes")
    parser.add_argument(
        "--no-seed-releases",
        action="store_true",
        help=(
            "Do not seed the candidate pool from verified Releases. Seeding is on by "
            "default so that a rate-limited Kaggle harvest degrades to re-verifying "
            "the incumbent instead of falling back to sample_submission."
        ),
    )
    parser.add_argument(
        "--seed-max-releases",
        type=int,
        default=3,
        help="How many verified Release archives may seed the candidate pool",
    )
    parser.add_argument("--max-workers", type=int, default=None, help="Verifier worker count")
    parser.add_argument(
        "--budget-minutes",
        type=float,
        default=270.0,
        help="Total build + verification budget in minutes (default 270)",
    )
    parser.add_argument("--stage-a-shots-x", type=int, default=None, help="Fast Stage A shots-per-x bound for invsqrt")
    parser.add_argument("--stage-a-dqi-shots", type=int, default=None, help="Fast Stage A num-shots bound for dqi")
    parser.add_argument("--stage-a-dfth-shots", type=int, default=None, help="Fast Stage A shots-per-address bound for dfthcsos")
    parser.add_argument(
        "--incumbent-gm",
        type=float,
        default=None,
        help="Hard monotonic floor: reject (do not publish) an archive whose worst-salt GM does not beat this",
    )
    parser.add_argument(
        "--min-gm-margin",
        type=float,
        default=0.0,
        help="Required improvement over --incumbent-gm (default 0.0, i.e. strictly greater)",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    salts = [s.strip() for s in args.salts.split(",")] if args.salts is not None else list(DEFAULT_SALTS)
    runner = VerifierRunner(
        paths=VerifierPaths.discover(args.work_dir),
        work_dir=args.work_dir,
        max_workers=args.max_workers,
    )
    summary = build_and_verify_submission(
        work_dir=args.work_dir,
        manifest_path=args.manifest,
        extra_dirs=args.extra_dir,
        out_zip=args.out_zip,
        summary_out=args.summary_out,
        verifier_runner=runner,
        salts=salts,
        run_optimizers=not args.no_optimize,
        total_budget_s=max(60.0, args.budget_minutes * 60.0),
        stage_a_shots_x=args.stage_a_shots_x,
        stage_a_dqi_shots=args.stage_a_dqi_shots,
        stage_a_dfth_shots=args.stage_a_dfth_shots,
        incumbent_worst_salt_gm=args.incumbent_gm,
        min_gm_margin=args.min_gm_margin,
        seed_releases=not args.no_seed_releases,
        seed_max_releases=args.seed_max_releases,
    )
    published = summary.get("published", summary["all_salts_pass"])
    print(
        f"Built {summary['submission_zip_path']} (sha256={str(summary['submission_zip_sha256'])[:12]}): "
        f"all_salts_pass={summary['all_salts_pass']}, "
        f"worst_salt_gm={summary['worst_salt_gm_score']:.5f}, published={published}"
    )
    if not published:
        print("::warning::Archive rejected by the monotonic gate; nothing was published.")
    return 0 if published else 1


if __name__ == "__main__":
    raise SystemExit(main())
