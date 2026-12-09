"""Discover competition components inside *referenced public datasets*.

Why this module exists
----------------------
``vqcc.portfolio_search`` only scanned ``downloads/harvest`` and
``downloads/top10`` — the per-kernel output trees.  Every kernel that ships a
circuit portfolio as a *dataset* (``dqi.kmb.xz``, ``dfthcsos__angle_k_3.kmb``,
``dfthcsos__submission.npz`` …) was therefore downloaded and then silently
ignored by the ranker, which is why the recorded portfolio space stayed
``1 x 1 x 3`` even when multi-gigabyte circuit atlases were present on disk.

The dataset naming conventions differ from the competition layout in three
ways, and all three are handled here:

1. **Flat ``__``-prefixed dfthcsos families** — ``dfthcsos__submission.npz``
   with sibling ``dfthcsos__angle_k_<k>.kmb`` files instead of a nested
   ``dfthcsos/`` directory.
2. **``.xz`` compression** — ``dqi.kmb.xz`` / ``invsqrt.kmb.xz`` must be
   decompressed (lazily, under a byte cap and a free-disk guard) before a
   verifier can read them, and the decompressed copy is what the archive must
   contain.
3. **Suffixed names** — ``invsqrt_v2.kmb``, ``dqi_best.kmb``,
   ``dfthcsos__angle_k_07.kmb`` all normalise onto the four members the
   submission format allows: ``invsqrt.kmb``, ``dqi.kmb``,
   ``dfthcsos/submission.npz`` and ``dfthcsos/angle_k_<n>.kmb``.

Nothing here attributes a score.  It only turns files into addressable
components; the official verifiers still decide what a component costs.
"""

from __future__ import annotations

import hashlib
import lzma
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Iterator, Sequence

#: ``angle_k_<n>.kmb`` possibly behind an arbitrary dataset prefix / ``.xz``.
_ANGLE_RE = re.compile(r"(?:^|[^a-z0-9])angle[_-]?k[_-]?0*(\d+)\.kmb(?:\.xz)?$", re.IGNORECASE)

#: Members the competition submission format accepts.
INVSQRT_NAME = "invsqrt.kmb"
DQI_NAME = "dqi.kmb"
NPZ_NAME = "submission.npz"

DEFAULT_MAX_XZ_BYTES = 2 * 1024 * 1024 * 1024  # refuse to inflate past 2 GiB
_MIN_FREE_DISK_BYTES = 1024 * 1024 * 1024  # keep 1 GiB of headroom


def sha256_file(path: Path | str, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def canonical_member_name(name: str) -> str | None:
    """Map a dataset artifact name onto its competition member name.

    Returns ``invsqrt.kmb``, ``dqi.kmb``, ``submission.npz``,
    ``angle_k_<n>.kmb`` or ``None`` when the file is not a portfolio member.
    """
    base = name.replace("\\", "/").rsplit("/", 1)[-1].strip().lower()
    if not base:
        return None
    stem = base[:-3] if base.endswith(".xz") else base
    if stem.endswith(".kmb") or stem.endswith(".kmx"):
        if "invsqrt" in stem or "inv_sqrt" in stem or "rsqrt" in stem:
            return INVSQRT_NAME
        if re.search(r"(?:^|[^a-z])dqi(?:[^a-z]|$)", stem):
            return DQI_NAME
    if base.endswith(NPZ_NAME):
        return NPZ_NAME
    match = _ANGLE_RE.search(base)
    if match:
        return f"angle_k_{int(match.group(1))}.kmb"
    return None


def component_task(member: str) -> str | None:
    if member == INVSQRT_NAME:
        return "invsqrt"
    if member == DQI_NAME:
        return "dqi"
    if member == NPZ_NAME or member.startswith("angle_k_"):
        return "dfthcsos"
    return None


@dataclass
class Materializer:
    """Decompress ``.xz`` artifacts on demand, under byte and disk guards."""

    cache_dir: Path
    max_bytes: int = DEFAULT_MAX_XZ_BYTES
    decompressed_bytes: int = 0
    skipped: list[dict[str, str]] = field(default_factory=list)

    def resolve(self, path: Path) -> Path | None:
        if not path.name.lower().endswith(".xz"):
            return path
        tag = sha256_file(path)[:16]
        target = self.cache_dir / f"{tag}_{path.name[:-3]}"
        if target.is_file():
            return target
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        free = shutil.disk_usage(self.cache_dir).free
        if free - self.max_bytes < _MIN_FREE_DISK_BYTES and free < self.max_bytes:
            self.skipped.append({"path": str(path), "reason": "low_free_disk"})
            return None
        written = 0
        tmp = target.with_suffix(target.suffix + ".part")
        try:
            with lzma.open(path, "rb") as src, open(tmp, "wb") as dst:
                for block in iter(lambda: src.read(1 << 20), b""):
                    written += len(block)
                    if written > self.max_bytes:
                        raise ValueError(f"decompressed size exceeds {self.max_bytes} bytes")
                    dst.write(block)
            tmp.replace(target)
        except Exception:  # pragma: no cover - corrupt archive / disk guard
            tmp.unlink(missing_ok=True)
            self.skipped.append({"path": str(path), "reason": "decompress_failed"})
            return None
        self.decompressed_bytes += written
        return target


def _iter_files(root: Path) -> Iterator[Path]:
    if root.is_file():
        yield root
        return
    if not root.is_dir():
        return
    for path in sorted(root.rglob("*")):
        if path.is_file():
            yield path


def discover_components(
    roots: Sequence[Path],
    *,
    materializer: Materializer,
    max_files: int = 20000,
) -> dict[str, list[dict]]:
    """Collect portfolio components from ``roots``.

    Returns ``{"invsqrt": [...], "dqi": [...], "dfthcsos": [...]}`` where each
    entry carries ``path`` (materialised, i.e. decompressed), ``member`` (the
    name it must take inside ``submission.zip``), ``key`` (SHA-256 of the
    materialised file), and ``source`` (the root it came from).
    """
    out: dict[str, list[dict]] = {"invsqrt": [], "dqi": [], "dfthcsos": []}
    seen: dict[str, set[str]] = {"invsqrt": set(), "dqi": set(), "dfthcsos": set()}
    scanned = 0

    for root in roots:
        root = Path(root)
        for path in _iter_files(root):
            scanned += 1
            if scanned > max_files:
                return out
            member = canonical_member_name(path.name)
            if member is None:
                continue
            task = component_task(member)
            if task in (None, "dfthcsos"):
                continue  # dfthcsos is assembled per family below
            resolved = materializer.resolve(path)
            if resolved is None:
                continue
            key = sha256_file(resolved)
            if key in seen[task]:
                continue
            seen[task].add(key)
            out[task].append(
                {
                    "path": resolved,
                    "member": member,
                    "key": key,
                    "source": str(path),
                    "root": str(root),
                }
            )

        # dfthcsos families: one npz + its sibling angle members, matched by the
        # shared prefix so `dfthcsos__submission.npz` never absorbs another
        # family that happens to live in the same flat directory.
        families: dict[tuple[Path, str], dict[str, object]] = {}
        for path in _iter_files(root):
            member = canonical_member_name(path.name)
            if member is None:
                continue
            if member == NPZ_NAME:
                prefix = path.name[: -len(NPZ_NAME)]
                entry = families.setdefault((path.parent, prefix), {"npz": None, "angles": {}})
                entry["npz"] = path  # type: ignore[index]
            elif member.startswith("angle_k_"):
                base = path.name[:-3] if path.name.lower().endswith(".xz") else path.name
                cut = base.lower().rfind("angle")
                prefix = base[:cut]
                entry = families.setdefault((path.parent, prefix), {"npz": None, "angles": {}})
                entry["angles"][member] = path  # type: ignore[index]
        for (parent, prefix), family in families.items():
            npz = family.get("npz")  # type: ignore[union-attr]
            angles = family.get("angles") or {}
            if npz is None or len(angles) < 2:  # type: ignore[arg-type]
                continue
            npz_resolved = materializer.resolve(Path(npz))  # type: ignore[arg-type]
            if npz_resolved is None:
                continue
            angle_members: list[tuple[str, Path]] = []
            ok = True
            for name, src in sorted(angles.items()):  # type: ignore[union-attr]
                resolved = materializer.resolve(Path(src))
                if resolved is None:
                    ok = False
                    break
                angle_members.append((name, resolved))
            if not ok:
                continue
            key = sha256_file(npz_resolved)
            for _name, resolved in angle_members:
                key += ":" + sha256_file(resolved)
            if key in seen["dfthcsos"]:
                continue
            seen["dfthcsos"].add(key)
            out["dfthcsos"].append(
                {
                    "path": npz_resolved,
                    "member": NPZ_NAME,
                    "key": key,
                    "source": str(npz),
                    "root": str(root),
                    "angles": angle_members,
                }
            )
    return out


def stage_members(
    staged: dict[str, Path],
    *,
    invsqrt: Path,
    dqi: Path,
    npz: Path,
    angles: Iterable[tuple[str, Path]],
    stage_dir: Path,
) -> Path:
    """Write a canonical ``submission.zip`` layout into ``stage_dir``."""
    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    dft = stage_dir / "dfthcsos"
    dft.mkdir(parents=True, exist_ok=True)
    shutil.copy2(invsqrt, stage_dir / INVSQRT_NAME)
    shutil.copy2(dqi, stage_dir / DQI_NAME)
    shutil.copy2(npz, dft / NPZ_NAME)
    for member, src in angles:
        target = dft / member
        shutil.copy2(src, target)
        staged[member] = target
    return stage_dir
