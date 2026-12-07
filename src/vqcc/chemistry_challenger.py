"""Selectively retrieve and verify public DF-THC chemistry parts.

The public ``manwithacat/vqcc-apache-public-circuits`` dataset is deliberately
large (tens of GB).  This module never downloads it wholesale: it fetches the
small chemistry metadata files, resolves the published best assembly (or a
metadata-compatible assembly), downloads only the referenced angle loaders and
factorization, and asks the official verifier whether the assembly is a real
improvement over the current public frontier.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import shutil
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from vqcc.build_submission import pack_submission_zip, stage_submission_dir
from vqcc.kaggle_client import (
    KaggleClient,
    _extract_http_status,
    _rel_path,
    _retry_kaggle_call,
    _safe_unpack_zip,
    _split_ref,
)
from vqcc.verifier_runner import (
    DEFAULT_SALTS,
    VerifierPaths,
    VerifierRunner,
    compute_sha256,
    write_verification_summary,
)

DEFAULT_DATASET_REF = "manwithacat/vqcc-apache-public-circuits"
DEFAULT_BASELINE_KERNEL = "kozykappa/vqcc-33-62521-sota-apex-tightness-audit"
BASELINE_KNOWN_WORST_GM = 33.62502
BASELINE_CHEMISTRY_QUBITS = 405
BASELINE_ANGLES_TOFFOLI = 6448.0
BASELINE_TOTAL_TOFFOLI = 12870.0
BASELINE_OVERHEAD_TOFFOLI = BASELINE_TOTAL_TOFFOLI - BASELINE_ANGLES_TOFFOLI

METADATA_FILES = (
    "manifest.csv",
    "vqcc_picks.py",
    "parts/assembly_best.json",
    "parts/angle_circuits.csv",
    "parts/factorizations.csv",
    "parts/compatibility.csv",
    "parts/word_tables.csv",
    "parts/word_table_blocks.csv",
    "parts/families.csv",
    "parts/events.csv",
)

_ANGLE_RE = re.compile(r"(?:^|/)angle_k_(\d+)\.(?:kmb|kmx)$", re.I)
_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_SHA12_RE = re.compile(r"(?<![0-9a-fA-F])[0-9a-fA-F]{12}(?![0-9a-fA-F])")
_PATH_KEYS = (
    "path",
    "file",
    "filename",
    "file_name",
    "local_path",
    "dataset_path",
    "source_path",
    "npz_path",
    "kmb_path",
    "circuit_path",
)
_SHA_KEYS = ("sha256", "sha_256", "hash", "checksum")


class ChemistryChallengerError(RuntimeError):
    """Raised when selective retrieval or verification cannot proceed."""


@dataclass(frozen=True)
class PartRef:
    """One dataset member needed by a chemistry assembly."""

    path: str
    sha256: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {"path": self.path, "sha256": self.sha256}


@dataclass
class AssemblySpec:
    """A complete angle-loader plus factorization assembly."""

    name: str
    npz: PartRef | None = None
    angles: dict[int, PartRef] = field(default_factory=dict)
    source: str = "assembly_best.json"
    estimated_cost: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def complete(self) -> bool:
        if self.npz is None or not self.angles:
            return False
        indices = sorted(self.angles)
        return indices == list(range(indices[-1] + 1))

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "source": self.source,
            "complete": self.complete,
            "npz": self.npz.as_dict() if self.npz else None,
            "angles": {str(k): self.angles[k].as_dict() for k in sorted(self.angles)},
            "estimated_cost": self.estimated_cost,
            "metadata": self.metadata,
        }


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_part_path(value: Any, dataset_ref: str = DEFAULT_DATASET_REF) -> str | None:
    """Normalize a dataset-relative member path and reject traversal/URLs."""
    if not isinstance(value, str):
        return None
    raw = value.strip().replace("\\", "/")
    if not raw or "://" in raw:
        return None
    marker = dataset_ref.strip("/") + "/"
    if marker in raw:
        raw = raw.split(marker, 1)[1]
    if "/kaggle/input/" in raw:
        raw = raw.split("/kaggle/input/", 1)[1]
        parts = raw.split("/")
        if len(parts) >= 2:
            raw = "/".join(parts[2:])
    while raw.startswith("./"):
        raw = raw[2:]
    raw = raw.lstrip("/")
    if not raw or raw.startswith("../") or "/../" in f"/{raw}":
        return None
    return raw


def _classify_part(path: str) -> tuple[str, int | None] | None:
    lowered = path.lower()
    if lowered.endswith(".npz"):
        return "npz", None
    match = _ANGLE_RE.search(path)
    if match:
        return "angle", int(match.group(1))
    return None


def _iter_strings(node: Any) -> Iterable[str]:
    if isinstance(node, str):
        yield node
    elif isinstance(node, Mapping):
        for value in node.values():
            yield from _iter_strings(value)
    elif isinstance(node, Sequence) and not isinstance(node, (bytes, bytearray)):
        for value in node:
            yield from _iter_strings(value)


def _iter_dicts(node: Any) -> Iterable[Mapping[str, Any]]:
    if isinstance(node, Mapping):
        yield node
        for value in node.values():
            yield from _iter_dicts(value)
    elif isinstance(node, Sequence) and not isinstance(node, (str, bytes, bytearray)):
        for value in node:
            yield from _iter_dicts(value)


def _expected_sha_for_path(node: Any, path: str, dataset_ref: str) -> str | None:
    """Find a SHA-256 recorded next to a path in arbitrary JSON metadata."""
    for item in _iter_dicts(node):
        candidate_path: str | None = None
        for key, value in item.items():
            if str(key).lower() in _PATH_KEYS or _classify_part(str(key)):
                normalized = _safe_part_path(value, dataset_ref)
                if normalized:
                    candidate_path = normalized
                    break
        if candidate_path != path:
            continue
        for key, value in item.items():
            if str(key).lower() in _SHA_KEYS and isinstance(value, str) and _SHA256_RE.match(value):
                return value.lower()
    return None


def _spec_from_node(node: Any, *, name: str, source: str, dataset_ref: str) -> AssemblySpec | None:
    """Extract one complete assembly from a JSON object or list item."""
    if not isinstance(node, Mapping):
        return None

    refs: list[tuple[str, int | None]] = []
    for key, value in node.items():
        if not isinstance(value, str):
            continue
        key_kind = _classify_part(str(key))
        value_path = _safe_part_path(value, dataset_ref)
        if value_path is None:
            continue
        value_kind = _classify_part(value_path)
        if key_kind and value_kind:
            refs.append((value_path, key_kind[1]))
        elif value_kind:
            refs.append((value_path, value_kind[1]))

    # Common layout: {"factorization": {...}, "loaders": [{"k": 0, "path": ...}]}.
    # If direct fields were incomplete, collect recognized members recursively.
    direct_npz = any(_classify_part(path) == ("npz", None) for path, _ in refs)
    direct_angles = {index for _, index in refs if index is not None}
    if not direct_npz or not direct_angles:
        for value in _iter_strings(node):
            path = _safe_part_path(value, dataset_ref)
            if path is None:
                continue
            kind = _classify_part(path)
            if kind is not None and (path, kind[1]) not in refs:
                refs.append((path, kind[1]))

    # Preserve explicit slot numbers attached to individual loader objects.
    for item in _iter_dicts(node):
        for key in ("k", "index", "slot", "angle_k", "angle_index"):
            if key not in item or not isinstance(item[key], (int, str)):
                continue
            try:
                forced_index = int(item[key])
            except (TypeError, ValueError):
                continue
            item_path = _row_path(item, dataset_ref)
            if item_path is None:
                continue
            refs = [(path, forced_index if path == item_path else index) for path, index in refs]

    npz: PartRef | None = None
    angles: dict[int, PartRef] = {}
    for path, index in refs:
        kind = _classify_part(path)
        if kind is None:
            continue
        sha = _expected_sha_for_path(node, path, dataset_ref)
        part = PartRef(path, sha)
        if kind[0] == "npz":
            npz = part
        elif kind[1] is not None:
            angles[kind[1]] = part

    spec = AssemblySpec(name=name, npz=npz, angles=angles, source=source)
    for key in ("cost", "verified_cost", "official_cost", "chemistry_cost"):
        value = node.get(key)
        if isinstance(value, (int, float)) and math.isfinite(float(value)):
            spec.estimated_cost = float(value)
            break
    spec.metadata = {
        str(key): value
        for key, value in node.items()
        if not isinstance(value, (Mapping, list)) and str(key).lower() not in _PATH_KEYS
    }
    return spec if spec.complete else None


def extract_assembly_specs(
    assembly_obj: Any,
    *,
    dataset_ref: str = DEFAULT_DATASET_REF,
) -> list[AssemblySpec]:
    """Extract complete assemblies from known and forward-compatible JSON layouts."""
    candidates: list[AssemblySpec] = []

    def add(node: Any, name: str, source: str) -> None:
        spec = _spec_from_node(node, name=name, source=source, dataset_ref=dataset_ref)
        if spec is not None:
            candidates.append(spec)

    add(assembly_obj, "assembly_best", "assembly_best.json")
    if isinstance(assembly_obj, Mapping):
        for key, value in assembly_obj.items():
            if isinstance(value, (Mapping, list)):
                add(value, str(key), f"assembly_best.json:{key}")
    elif isinstance(assembly_obj, list):
        for idx, value in enumerate(assembly_obj):
            add(value, f"assembly_{idx}", f"assembly_best.json[{idx}]")

    # De-duplicate identical assemblies reached through nested containers.
    unique: dict[tuple[str, tuple[tuple[int, str], ...]], AssemblySpec] = {}
    for spec in candidates:
        key = (
            spec.npz.path if spec.npz else "",
            tuple((k, spec.angles[k].path) for k in sorted(spec.angles)),
        )
        unique.setdefault(key, spec)
    return list(unique.values())


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open("r", encoding="utf-8", errors="replace", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def _row_get(row: Mapping[str, Any], keys: Iterable[str]) -> str:
    lowered = {str(k).lower(): v for k, v in row.items()}
    for key in keys:
        value = lowered.get(key.lower())
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""


def _row_path(row: Mapping[str, Any], dataset_ref: str) -> str | None:
    for key in _PATH_KEYS:
        normalized = _safe_part_path(row.get(key), dataset_ref)
        if normalized:
            return normalized
    # Some catalogues use a SHA-only member name; recover the extension from context.
    for key, value in row.items():
        if str(key).lower() in {"member", "dataset_member", "relative_path"}:
            normalized = _safe_part_path(value, dataset_ref)
            if normalized:
                return normalized
    return None


def _row_sha(row: Mapping[str, Any]) -> str | None:
    value = _row_get(row, _SHA_KEYS)
    return value.lower() if _SHA256_RE.match(value) else None


def _row_float(row: Mapping[str, Any], keys: Iterable[str]) -> float | None:
    raw = _row_get(row, keys)
    if not raw:
        return None
    try:
        value = float(raw)
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def _metadata_tokens(assembly_obj: Any) -> set[str]:
    tokens: set[str] = set()
    for value in _iter_strings(assembly_obj):
        tokens.add(value.strip())
        tokens.update(match.group(0).lower() for match in _SHA12_RE.finditer(value))
    if isinstance(assembly_obj, Mapping):
        for value in assembly_obj.values():
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                tokens.add(str(value))
    return {token for token in tokens if token}


def _row_matches_tokens(row: Mapping[str, Any], tokens: set[str]) -> bool:
    for key, value in row.items():
        if value is None:
            continue
        text = str(value).strip()
        if text in tokens:
            return True
        lowered = text.lower()
        if len(lowered) >= 8 and any(token.lower() in lowered for token in tokens if len(token) >= 8):
            return True
    return False


def extract_specs_from_catalogues(
    assembly_obj: Any,
    angle_rows: Sequence[Mapping[str, Any]],
    factorization_rows: Sequence[Mapping[str, Any]],
    *,
    dataset_ref: str = DEFAULT_DATASET_REF,
) -> list[AssemblySpec]:
    """Fallback for assembly JSON that names catalogue rows instead of paths."""
    tokens = _metadata_tokens(assembly_obj)
    if not tokens:
        return []

    selected_angles: dict[int, tuple[float, PartRef]] = {}
    for row in angle_rows:
        path = _row_path(row, dataset_ref)
        kind = _classify_part(path) if path is not None else None
        if kind is None or kind[0] != "angle" or kind[1] is None:
            continue
        if not _row_matches_tokens(row, tokens):
            continue
        index = kind[1]
        toffolis = _row_float(row, ("toffolis", "toffoli_count", "t_count", "cost")) or float("inf")
        part = PartRef(path, _row_sha(row))
        current = selected_angles.get(index)
        if current is None or toffolis < current[0]:
            selected_angles[index] = (toffolis, part)

    selected_factorizations: list[tuple[float, PartRef]] = []
    for row in factorization_rows:
        path = _row_path(row, dataset_ref)
        if path is None or not path.lower().endswith(".npz"):
            continue
        if not _row_matches_tokens(row, tokens):
            continue
        lam = _row_float(row, ("lambda_eff", "lambda", "lc u_normalization", "lcu_normalization"))
        selected_factorizations.append((lam or float("inf"), PartRef(path, _row_sha(row))))

    if not selected_angles or not selected_factorizations:
        return []
    selected_factorizations.sort(key=lambda item: item[0])
    spec = AssemblySpec(
        name="catalogue_assembly",
        npz=selected_factorizations[0][1],
        angles={index: value[1] for index, value in selected_angles.items()},
        source="assembly_best.json+catalogues",
        metadata={"matched_tokens": sorted(tokens)[:50]},
    )
    return [spec] if spec.complete else []


def _truthy(value: Any) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "y", "pass", "passed", "ok"}


def extract_specs_from_compatibility(
    angle_rows: Sequence[Mapping[str, Any]],
    factorization_rows: Sequence[Mapping[str, Any]],
    compatibility_rows: Sequence[Mapping[str, Any]],
    block_rows: Sequence[Mapping[str, Any]],
    *,
    dataset_ref: str = DEFAULT_DATASET_REF,
    qubits: int = BASELINE_CHEMISTRY_QUBITS,
    overhead_toffoli: float = BASELINE_OVERHEAD_TOFFOLI,
) -> list[AssemblySpec]:
    """Build mixed assemblies from compatibility results and cheapest table loaders.

    ``word_table_blocks.csv`` identifies the cheapest compiled loader for every
    ``(table_key, slot_k`` transition.  ``compatibility.csv`` says which
    factorizations are accurate on that table.  Combining the two yields
    candidates that no single public family may contain.
    """
    parts_by_id: dict[str, Mapping[str, Any]] = {}
    for row in angle_rows:
        part_id = _row_get(row, ("part_id", "id", "angle_part_id"))
        if part_id:
            parts_by_id[part_id] = row

    factors_by_sha: dict[str, Mapping[str, Any]] = {}
    for row in factorization_rows:
        sha = _row_get(row, ("npz_sha256", "sha256", "file_sha256")).lower()
        if sha:
            factors_by_sha[sha] = row

    # Pick the cheapest known compiler for each table transition.
    best_blocks: dict[tuple[str, int], tuple[float, Mapping[str, Any]]] = {}
    for row in block_rows:
        table_key = _row_get(row, ("table_key", "table"))
        raw_slot = _row_get(row, ("angle_loader_k", "slot_k", "k", "slot"))
        part_id = _row_get(row, ("cheapest_part_id", "part_id", "best_part_id"))
        if not table_key or not part_id:
            continue
        try:
            slot = int(raw_slot)
        except (TypeError, ValueError):
            continue
        toffolis = _row_float(
            row,
            ("cheapest_toffoli", "first_toffoli", "toffoli", "toffoli_per_shot"),
        )
        if toffolis is None and part_id in parts_by_id:
            toffolis = _row_float(
                parts_by_id[part_id],
                ("toffoli_per_shot_min", "toffoli_per_shot", "static_toffoli"),
            )
        score = toffolis if toffolis is not None else float("inf")
        key = (table_key, slot)
        current = best_blocks.get(key)
        if current is None or score < current[0]:
            best_blocks[key] = (score, row)

    specs: list[AssemblySpec] = []
    seen: set[tuple[str, tuple[tuple[int, str], ...]]] = set()
    for compat in compatibility_rows:
        if not _truthy(compat.get("pass")) or not _truthy(compat.get("tree_match", "True")):
            continue
        table_key = _row_get(compat, ("table_key", "table"))
        npz_sha = _row_get(compat, ("npz_sha256", "factorization_sha256", "sha256")).lower()
        factor = factors_by_sha.get(npz_sha)
        if not table_key or factor is None:
            continue
        npz_path = _row_path(factor, dataset_ref)
        if npz_path is None or not npz_path.lower().endswith(".npz"):
            continue

        table_blocks = sorted(
            ((slot, value) for (key, slot), value in best_blocks.items() if key == table_key),
            key=lambda item: item[0],
        )
        if not table_blocks:
            continue
        slots = [slot for slot, _ in table_blocks]
        if slots != list(range(slots[-1] + 1)):
            continue

        angles: dict[int, PartRef] = {}
        total_toffoli = 0.0
        complete = True
        for slot, (block_cost, block) in table_blocks:
            part_id = _row_get(block, ("cheapest_part_id", "part_id", "best_part_id"))
            part = parts_by_id.get(part_id)
            if part is None:
                complete = False
                break
            path = _row_path(part, dataset_ref)
            if path is None or _classify_part(path) != ("angle", slot):
                complete = False
                break
            sha = _row_get(part, ("file_sha256", "sha256")).lower() or None
            angles[slot] = PartRef(path, sha if sha and _SHA256_RE.match(sha) else None)
            if math.isfinite(block_cost):
                total_toffoli += block_cost
        if not complete or not angles:
            continue

        lambda_eff = _row_float(compat, ("lambda_eff", "lambda"))
        if lambda_eff is None or lambda_eff <= 0.0 or total_toffoli <= 0.0:
            continue
        angles_toffoli = total_toffoli
        total_toffoli += float(overhead_toffoli)
        predicted = lambda_eff * total_toffoli * float(qubits)
        spec = AssemblySpec(
            name=f"compat_{npz_sha[:12]}_{table_key[:12]}",
            npz=PartRef(npz_path, npz_sha),
            angles=angles,
            source="compatibility.csv+word_table_blocks.csv",
            estimated_cost=predicted,
            metadata={
                "table_key": table_key,
                "table_label": _row_get(compat, ("table_label", "stable_label")),
                "npz_sha256": npz_sha,
                "lambda_eff": lambda_eff,
                "angles_toffoli": angles_toffoli,
                "overhead_toffoli": float(overhead_toffoli),
                "total_toffoli": total_toffoli,
                "qubits": qubits,
            },
        )
        key = (spec.npz.path, tuple((k, spec.angles[k].path) for k in sorted(spec.angles)))
        if key not in seen:
            seen.add(key)
            specs.append(spec)

    specs.sort(key=lambda spec: spec.estimated_cost or float("inf"))
    return specs


def _download_dataset_file(
    client: KaggleClient,
    dataset_ref: str,
    file_name: str,
    cache_dir: Path,
) -> Path:
    """Download one dataset member without materializing the full dataset archive."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    target = cache_dir / file_name
    if target.is_file() and target.stat().st_size > 0:
        return target

    api = client.authenticate()
    result = _retry_kaggle_call(
        lambda: api.dataset_download_file(
            dataset_ref,
            file_name=file_name,
            path=str(cache_dir),
            quiet=True,
            unzip=True,
        ),
        sleep_fn=client._sleep_fn,
        max_attempts=3,
        base_delay=2.0,
        max_delay=15.0,
    )

    candidates = [target, cache_dir / Path(file_name).name]
    if isinstance(result, (str, os.PathLike)):
        result_path = Path(result)
        candidates.extend([result_path, cache_dir / result_path.name])
    for candidate in candidates:
        if candidate.is_file() and candidate.stat().st_size > 0:
            if candidate.resolve() != target.resolve():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(candidate), str(target))
            client.budget.record(target.stat().st_size)
            return target

    # Kaggle SDK versions differ in whether they preserve subdirectories.
    matches = [p for p in cache_dir.rglob(Path(file_name).name) if p.is_file()]
    if len(matches) == 1:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(matches[0]), str(target))
        client.budget.record(target.stat().st_size)
        return target
    raise ChemistryChallengerError(
        f"Kaggle reported success for {dataset_ref}/{file_name}, but no local file was found"
    )


def fetch_metadata(
    client: KaggleClient,
    dataset_ref: str,
    cache_dir: Path,
) -> dict[str, Any]:
    """Fetch only small metadata members; missing optional catalogues are recorded."""
    downloaded: dict[str, dict[str, Any]] = {}
    for file_name in METADATA_FILES:
        try:
            path = _download_dataset_file(client, dataset_ref, file_name, cache_dir)
            downloaded[file_name] = {
                "status": "ok",
                "path": _rel_path(path, client.work_dir),
                "bytes": path.stat().st_size,
                "sha256": compute_sha256(path),
            }
        except Exception as exc:
            status = _extract_http_status(exc)
            downloaded[file_name] = {
                "status": "missing" if status == 404 else "error",
                "error": str(exc),
            }
            if file_name == "parts/assembly_best.json":
                raise
    return downloaded


def _download_baseline_archive(
    client: KaggleClient,
    kernel_ref: str,
    downloads_dir: Path,
) -> Path:
    """Download only submission.zip from the pinned public-frontier kernel."""
    owner, slug = _split_ref(kernel_ref)
    output_files, _ = client._list_kernel_session_output_pages(owner, slug)
    selected = [
        item for item in output_files
        if item.get("file_name", "").replace("\\", "/").endswith("submission.zip")
    ]
    if not selected:
        raise ChemistryChallengerError(f"No submission.zip found in {kernel_ref} output")
    selected.sort(key=lambda item: len(item["file_name"]))
    archive = downloads_dir / "baseline" / f"{owner}__{slug}" / "submission.zip"
    if not archive.is_file() or archive.stat().st_size == 0:
        client._stream_download(selected[0]["url"], archive)
    unpacked = archive.parent / "_unpacked"
    if not unpacked.is_dir():
        _safe_unpack_zip(
            archive,
            unpacked,
            budget=client.budget,
            sha256_blobs=client._sha256_blobs,
        )
    nested = unpacked / "submission"
    return nested if nested.is_dir() else unpacked


def _stage_assembly(
    client: KaggleClient,
    dataset_ref: str,
    spec: AssemblySpec,
    cache_dir: Path,
    candidate_dir: Path,
) -> Path:
    if not spec.complete or spec.npz is None:
        raise ChemistryChallengerError(f"Incomplete assembly spec: {spec.name}")
    dft_dir = candidate_dir / "dfthcsos"
    if dft_dir.exists():
        shutil.rmtree(dft_dir)
    dft_dir.mkdir(parents=True)

    def copy_part(part: PartRef, dest: Path) -> dict[str, Any]:
        src = _download_dataset_file(client, dataset_ref, part.path, cache_dir)
        actual_sha = compute_sha256(src)
        if part.sha256 is not None and actual_sha != part.sha256.lower():
            raise ChemistryChallengerError(
                f"SHA-256 mismatch for {part.path}: expected {part.sha256}, got {actual_sha}"
            )
        shutil.copy2(src, dest)
        return {"path": part.path, "sha256": actual_sha, "bytes": dest.stat().st_size}

    receipts = {"npz": copy_part(spec.npz, dft_dir / "submission.npz"), "angles": {}}
    for index in sorted(spec.angles):
        receipts["angles"][str(index)] = copy_part(
            spec.angles[index], dft_dir / f"angle_k_{index}.kmb"
        )
    (candidate_dir / "part_receipts.json").write_text(
        json.dumps(receipts, indent=2), encoding="utf-8"
    )
    return candidate_dir


def _result_record(result: Mapping[str, Any], elapsed_s: float | None = None) -> dict[str, Any]:
    record = dict(result)
    if elapsed_s is not None:
        record["wall_seconds"] = round(elapsed_s, 3)
    return record


def run_challenger(
    work_dir: Path | str = ".",
    *,
    dataset_ref: str = DEFAULT_DATASET_REF,
    baseline_kernel: str = DEFAULT_BASELINE_KERNEL,
    salts: Sequence[str] = DEFAULT_SALTS,
    max_candidates: int = 4,
    download_competition: bool = True,
) -> dict[str, Any]:
    """Run the selective chemistry challenger and write its durable report."""
    root = Path(work_dir).resolve()
    artifacts = root / "artifacts"
    artifacts.mkdir(parents=True, exist_ok=True)
    report_path = artifacts / "chemistry_challenger_report.json"
    result_path = artifacts / "chemistry_challenger_result.json"
    summary_path = artifacts / "verification_summary.json"
    for path in (summary_path, result_path):
        path.unlink(missing_ok=True)

    report: dict[str, Any] = {
        "started_at_utc": _utc_now(),
        "dataset_ref": dataset_ref,
        "baseline_kernel": baseline_kernel,
        "baseline_known_worst_gm": BASELINE_KNOWN_WORST_GM,
        "improved": False,
        "metadata": {},
        "assembly_specs": [],
        "candidates": [],
    }
    client = KaggleClient(work_dir=root, max_source_bytes=2 * 1024 * 1024 * 1024)
    downloads_dir = root / "downloads"
    cache_dir = downloads_dir / "apache_parts"

    try:
        if download_competition:
            kickmix = downloads_dir / "competition" / "kickmix" / "kickmix.so"
            fcidump = downloads_dir / "competition" / "verifiers" / "dfthcsos" / "FeMoCo76o113e.fcidump"
            if not kickmix.is_file() or not fcidump.is_file():
                report["competition_files"] = client.download_competition_files(output_dir=downloads_dir)

        report["metadata"] = fetch_metadata(client, dataset_ref, cache_dir)
        catalogue_names = (
            "manifest.csv",
            "parts/angle_circuits.csv",
            "parts/factorizations.csv",
            "parts/compatibility.csv",
            "parts/word_tables.csv",
            "parts/word_table_blocks.csv",
            "parts/families.csv",
            "parts/events.csv",
        )
        catalogues = {name: _read_csv(cache_dir / name) for name in catalogue_names}
        report["csv_headers"] = {
            name: list(rows[0]) if rows else [] for name, rows in catalogues.items()
        }
        assembly_path = cache_dir / "parts" / "assembly_best.json"
        assembly_obj = json.loads(assembly_path.read_text(encoding="utf-8"))
        specs = extract_assembly_specs(assembly_obj, dataset_ref=dataset_ref)
        if not specs:
            specs.extend(
                extract_specs_from_catalogues(
                    assembly_obj,
                    catalogues["parts/angle_circuits.csv"],
                    catalogues["parts/factorizations.csv"],
                    dataset_ref=dataset_ref,
                )
            )
        specs.extend(
            extract_specs_from_compatibility(
                catalogues["parts/angle_circuits.csv"],
                catalogues["parts/factorizations.csv"],
                catalogues["parts/compatibility.csv"],
                catalogues["parts/word_table_blocks.csv"],
                dataset_ref=dataset_ref,
            )
        )
        deduped: dict[tuple[str, tuple[tuple[int, str], ...]], AssemblySpec] = {}
        for spec in specs:
            if not spec.complete or spec.npz is None:
                continue
            key = (
                spec.npz.path,
                tuple((k, spec.angles[k].path) for k in sorted(spec.angles)),
            )
            deduped.setdefault(key, spec)
        specs = sorted(
            deduped.values(),
            key=lambda spec: spec.estimated_cost or float("inf"),
        )
        report["assembly_specs"] = [spec.as_dict() for spec in specs]
        report["candidate_predictions"] = [
            {
                "name": spec.name,
                "source": spec.source,
                "estimated_cost": spec.estimated_cost,
                "lambda_eff": spec.metadata.get("lambda_eff"),
                "angles_toffoli": spec.metadata.get("angles_toffoli"),
                "total_toffoli": spec.metadata.get("total_toffoli"),
                "table_key": spec.metadata.get("table_key"),
                "npz": spec.npz.path if spec.npz else None,
            }
            for spec in specs[:20]
        ]
        table_predictions: list[dict[str, Any]] = []
        seen_tables: set[str] = set()
        for spec in specs:
            table_key = str(spec.metadata.get("table_key") or "")
            if not table_key or table_key in seen_tables:
                continue
            seen_tables.add(table_key)
            table_predictions.append(
                {
                    "table_key": table_key,
                    "table_label": spec.metadata.get("table_label"),
                    "lambda_eff": spec.metadata.get("lambda_eff"),
                    "angles_toffoli": spec.metadata.get("angles_toffoli"),
                    "total_toffoli": spec.metadata.get("total_toffoli"),
                    "estimated_cost": spec.estimated_cost,
                    "npz": spec.npz.path if spec.npz else None,
                }
            )
        report["table_predictions"] = table_predictions[:30]
        if not specs:
            raise ChemistryChallengerError(
                "Could not resolve a complete chemistry assembly from assembly_best.json or catalogues"
            )

        baseline_root = _download_baseline_archive(client, baseline_kernel, downloads_dir)
        baseline_chemistry = baseline_root / "dfthcsos"
        baseline_invsqrt = baseline_root / "invsqrt.kmb"
        baseline_dqi = baseline_root / "dqi.kmb"
        for required in (baseline_chemistry / "submission.npz", baseline_invsqrt, baseline_dqi):
            if not required.is_file():
                raise ChemistryChallengerError(f"Pinned baseline is missing {required}")

        runner = VerifierRunner(paths=VerifierPaths.discover(root), work_dir=root)
        baseline_result = runner.verify_dfthcsos(
            baseline_chemistry,
            salt="",
            strict_margins=False,
        )
        report["baseline_chemistry"] = _result_record(baseline_result)
        if baseline_result.get("status") != "PASS" or baseline_result.get("cost") is None:
            raise ChemistryChallengerError(
                f"Pinned baseline chemistry failed official verification: {baseline_result}"
            )
        baseline_cost = float(baseline_result["cost"])

        best: dict[str, Any] | None = None
        verification_specs = [
            spec
            for spec in specs
            if spec.estimated_cost is None or float(spec.estimated_cost) < baseline_cost
        ]
        report["verification_spec_count"] = len(verification_specs)
        for idx, spec in enumerate(verification_specs[: max(1, int(max_candidates))]):
            candidate_root = artifacts / "chemistry_challenger" / "candidates" / f"{idx:02d}_{spec.name}"
            candidate_dir = _stage_assembly(
                client, dataset_ref, spec, cache_dir, candidate_root
            )
            result = runner.verify_dfthcsos(
                candidate_dir / "dfthcsos",
                salt="",
                strict_margins=False,
            )
            entry = {
                "spec": spec.as_dict(),
                "candidate_dir": _rel_path(candidate_dir, root),
                "verification": _result_record(result),
            }
            report["candidates"].append(entry)
            if (
                result.get("status") == "PASS"
                and result.get("cost") is not None
                and float(result["cost"]) < baseline_cost
                and (best is None or float(result["cost"]) < float(best["verification"]["cost"]))
            ):
                best = entry

        if best is None:
            report["conclusion"] = "no_verified_chemistry_improvement"
            report["finished_at_utc"] = _utc_now()
            report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
            result_path.write_text(
                json.dumps({"improved": False, "reason": report["conclusion"]}, indent=2),
                encoding="utf-8",
            )
            return report

        staging = artifacts / "chemistry_challenger" / "staged_submission"
        stage_submission_dir(
            staging,
            invsqrt_path=baseline_invsqrt,
            dqi_path=baseline_dqi,
            dfthcsos_dir=root / best["candidate_dir"] / "dfthcsos",
            kickmix_dir=runner.paths.kickmix_dir,
        )
        submission_zip = artifacts / "submission.zip"
        pack_submission_zip(staging, submission_zip)
        salt_list = list(salts) if salts else [""]
        summary = runner.verify_submission_zip(
            submission_zip,
            salts=salt_list,
            stage="B",
            strict_margins=True,
            require_dqi_zero_failures=True,
            candidate_provenance={
                "invsqrt": f"baseline:{baseline_kernel}",
                "dqi": f"baseline:{baseline_kernel}",
                "dfthcsos": f"chemistry-challenger:{best['spec']['name']}",
            },
            display_zip_path=_rel_path(submission_zip, root),
        )
        summary["chemistry_challenger"] = {
            "dataset_ref": dataset_ref,
            "assembly": best["spec"],
            "baseline_chemistry_cost": baseline_cost,
            "candidate_chemistry_cost": best["verification"].get("cost"),
        }
        worst_gm = float(summary.get("worst_salt_gm_score") or 0.0)
        improved = bool(
            summary.get("all_salts_pass")
            and worst_gm > BASELINE_KNOWN_WORST_GM
        )
        report["improved"] = improved
        report["selected_candidate"] = best
        report["final_worst_salt_gm_score"] = worst_gm
        report["conclusion"] = "verified_improvement" if improved else "verified_but_not_above_baseline"
        report["finished_at_utc"] = _utc_now()
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        result_path.write_text(
            json.dumps(
                {
                    "improved": improved,
                    "reason": report["conclusion"],
                    "worst_salt_gm_score": worst_gm,
                    "submission_zip_sha256": summary.get("submission_zip_sha256"),
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        if improved:
            write_verification_summary(summary, summary_path)
        else:
            summary_path.unlink(missing_ok=True)
        return report
    except Exception as exc:
        report["error"] = str(exc)
        report["finished_at_utc"] = _utc_now()
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        result_path.write_text(
            json.dumps({"improved": False, "reason": "error", "error": str(exc)}, indent=2),
            encoding="utf-8",
        )
        raise


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Selective public chemistry-parts challenger")
    parser.add_argument("--work-dir", default=".")
    parser.add_argument("--dataset-ref", default=DEFAULT_DATASET_REF)
    parser.add_argument("--baseline-kernel", default=DEFAULT_BASELINE_KERNEL)
    parser.add_argument("--salts", default=",".join(DEFAULT_SALTS))
    parser.add_argument("--max-candidates", type=int, default=4)
    parser.add_argument("--skip-competition-download", action="store_true")
    args = parser.parse_args(list(argv) if argv is not None else None)
    salts = [salt.strip() for salt in args.salts.split(",") if salt.strip()]
    if args.max_candidates <= 0:
        parser.error("--max-candidates must be positive")
    report = run_challenger(
        args.work_dir,
        dataset_ref=args.dataset_ref,
        baseline_kernel=args.baseline_kernel,
        salts=salts,
        max_candidates=args.max_candidates,
        download_competition=not args.skip_competition_download,
    )
    print(
        json.dumps(
            {
                "improved": report.get("improved", False),
                "conclusion": report.get("conclusion"),
                "report": "artifacts/chemistry_challenger_report.json",
                "final_worst_salt_gm_score": report.get("final_worst_salt_gm_score"),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
