"""Ingest the *contents* of the top-10 scoring Kaggle code entries into git.

Background
----------
``vqcc.kaggle_client`` already downloads the ten highest-scoring competition
kernels (``sortBy=scoreDescending``, competition ``161954``) and unpacks their
``submission.zip`` outputs.  But it keeps everything under ``downloads/`` — a
git-ignored tree that exists only on an Actions runner — so the repository
itself never contains the notebooks, the run logs, or the input/output data the
entries reference.  Every study so far therefore had to *quote* the manifest
instead of reading the entry.

This module closes that gap.  Given a downloaded ``downloads/top10`` tree it
writes a compact, reviewable, git-committable snapshot under
``analysis/top10_entries/``:

    analysis/top10_entries/
      README.md                     # human index (rank, ref, claim, files)
      manifest.json                 # machine index + SHA-256 of every file kept
      01_owner__slug/
        metadata.json               # kernel-metadata.json verbatim
        notebook.ipynb              # the entry's code (verbatim)
        notebook.py                 # flattened source for reading/diffing
        run.log                     # the run log, tail-bounded
        input/ ...                  # the entry's input data (small files only)
        output/ ...                 # its output data (small files only)
        FILES.md                    # per-file inventory with sizes and hashes

Rules that make it safe to commit:

* **Text only, size bounded.**  Notebooks, logs, JSON/CSV/MD/TXT receipts and
  Python sources are copied up to ``--max-text-bytes`` each; binaries
  (``.kmb``, ``.npz``, ``.zip``, …) are never copied — only hashed and listed.
* **Deduplication is preserved.**  Two entries that ship byte-identical
  ``submission.zip`` outputs are recorded with the same SHA-256 so the study can
  state the real component count without re-downloading anything.
* **No score is invented.**  A claimed score is what the kernel title / log /
  notebook contains (``vqcc.kaggle_client._extract_claimed_score``); the
  *measured* score only ever comes from the official verifier or Kaggle.

Usage::

    PYTHONPATH=src python -m vqcc.top10_ingest \
        --top-dir downloads/top10 \
        --out-dir analysis/top10_entries \
        --max-text-bytes 262144
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence

#: Extensions worth committing: code, logs, small tabular data, receipts.
TEXT_SUFFIXES = {
    ".py": "text",
    ".ipynb": "text",
    ".log": "text",
    ".txt": "text",
    ".md": "text",
    ".json": "text",
    ".csv": "text",
    ".tsv": "text",
    ".yaml": "text",
    ".yml": "text",
    ".cfg": "text",
    ".toml": "text",
    ".sbom": "text",
    ".out": "text",
}

#: Extensions that are portfolio binaries: hashed and listed, never copied.
BINARY_SUFFIXES = {".kmb", ".kmx", ".npz", ".zip", ".xz", ".npy", ".h5", ".pt", ".pkl"}

DEFAULT_MAX_TEXT_BYTES = 256 * 1024
LOG_TAIL_BYTES = 96 * 1024


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def flatten_notebook(nb: dict[str, Any]) -> str:
    """Render notebook cells as ``# %% [cell N]`` separated source blocks."""
    out: list[str] = []
    for index, cell in enumerate(nb.get("cells") or [], start=1):
        kind = str(cell.get("cell_type") or "code")
        src = cell.get("source")
        body = "".join(src) if isinstance(src, list) else (src or "")
        if not body.strip():
            continue
        out.append(f"# %% [cell {index}: {kind}]")
        out.append(body.rstrip())
        out.append("")
    return "\n".join(out)


def _tail_text(path: Path, limit: int = LOG_TAIL_BYTES) -> str:
    data = path.read_bytes()
    if len(data) <= limit:
        return data.decode("utf-8", errors="replace")
    head = data[: limit // 4].decode("utf-8", errors="replace")
    tail = data[-3 * limit // 4 :].decode("utf-8", errors="replace")
    return f"{head}\n... [truncated {len(data) - limit} bytes] ...\n{tail}"


def _entry_dirs(top_dir: Path, *, search_root: Path | None = None) -> list[Path]:
    """Kernel directories to snapshot.

    ``downloads/top10`` is the layout ``fetch_top_kernels`` writes; when a run
    used the other client entry point the trees can land anywhere under
    ``downloads/``, so fall back to discovering every directory that carries a
    ``kernel-metadata.json`` and rank them by their ``NN_`` prefix.
    """
    if top_dir.is_dir():
        found = sorted(p for p in top_dir.iterdir() if p.is_dir())
        if found:
            return found
    root = search_root or top_dir.parent
    if not root.is_dir():
        return []
    seen: dict[str, Path] = {}
    for meta in root.rglob("kernel-metadata.json"):
        if "_unpacked" in meta.parts or "_staging" in meta.parts:
            continue
        seen.setdefault(meta.parent.name, meta.parent)
    return sorted(seen.values(), key=lambda p: p.name)


def _pick_notebook(entry_dir: Path) -> Path | None:
    preferred = sorted(
        (
            p
            for p in entry_dir.iterdir()
            if p.is_file() and p.suffix.lower() in {".ipynb", ".py", ".r", ".jl"}
        ),
        key=lambda p: (p.suffix.lower() != ".ipynb", p.name),
    )
    return preferred[0] if preferred else None


def _pick_log(entry_dir: Path) -> Path | None:
    logs = sorted(
        (p for p in entry_dir.iterdir() if p.is_file() and p.suffix.lower() == ".log"),
        key=lambda p: p.stat().st_size,
        reverse=True,
    )
    return logs[0] if logs else None


def _copy_bounded(src: Path, dest: Path, max_bytes: int) -> dict[str, Any]:
    """Copy ``src`` to ``dest`` when it is small enough; always return a record."""
    size = src.stat().st_size
    rec: dict[str, Any] = {
        "src": src.as_posix(),
        "name": src.name,
        "size_bytes": size,
        "sha256": sha256_file(src),
        "copied": False,
        "reason": None,
    }
    suffix = src.suffix.lower()
    if suffix in BINARY_SUFFIXES:
        rec["reason"] = "binary_not_committed"
        return rec
    if suffix not in TEXT_SUFFIXES:
        rec["reason"] = "non_text_not_committed"
        return rec
    if size > max_bytes:
        rec["reason"] = f"too_large:{size}"
        return rec
    dest.parent.mkdir(parents=True, exist_ok=True)
    if suffix == ".log":
        dest.write_text(_tail_text(src), encoding="utf-8")
    else:
        shutil.copyfile(src, dest)
    rec["copied"] = True
    rec["dest"] = dest.as_posix()
    return rec


def ingest_entry(entry_dir: Path, out_root: Path, *, max_text_bytes: int) -> dict[str, Any]:
    """Snapshot one downloaded kernel directory into the git tree."""
    name = entry_dir.name
    dest_dir = out_root / name
    if dest_dir.exists():
        shutil.rmtree(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)

    record: dict[str, Any] = {
        "dir": name,
        "ref": name.split("__", 1)[1].replace("__", "/") if "__" in name else name,
        "rank": int(name.split("_", 1)[0]) if name.split("_", 1)[0].isdigit() else None,
        "files": [],
        "notebook": None,
        "log": None,
        "sources": {},
        "title": None,
        "claimed_score": None,
    }

    meta_path = entry_dir / "kernel-metadata.json"
    if meta_path.is_file():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        (dest_dir / "metadata.json").write_text(
            json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        record["title"] = meta.get("title")
        record["ref"] = meta.get("id") or record["ref"]
        record["sources"] = {
            "competition": list(meta.get("competition_sources") or []),
            "datasets": list(meta.get("dataset_sources") or []),
            "kernels": list(meta.get("kernel_sources") or []),
            "models": list(meta.get("model_sources") or []),
        }
        record["files"].append(
            {
                "name": "kernel-metadata.json",
                "size_bytes": meta_path.stat().st_size,
                "sha256": sha256_file(meta_path),
                "copied": True,
                "dest": (dest_dir / "metadata.json").as_posix(),
            }
        )

    nb_path = _pick_notebook(entry_dir)
    if nb_path is not None:
        suffix = nb_path.suffix.lower()
        target = dest_dir / f"notebook{suffix}"
        shutil.copyfile(nb_path, target)
        record["notebook"] = target.as_posix()
        record["files"].append(
            {
                "name": nb_path.name,
                "size_bytes": nb_path.stat().st_size,
                "sha256": sha256_file(nb_path),
                "copied": True,
                "dest": target.as_posix(),
            }
        )
        if suffix == ".ipynb":
            try:
                nb = json.loads(nb_path.read_text(encoding="utf-8", errors="replace"))
                flat = flatten_notebook(nb)
                if flat.strip():
                    flat_path = dest_dir / "notebook.py"
                    flat_path.write_text(flat + "\n", encoding="utf-8")
                    record["notebook_flat"] = flat_path.as_posix()
                    record["cells"] = len(nb.get("cells") or [])
            except Exception as exc:  # pragma: no cover - malformed notebook
                record["notebook_error"] = f"{type(exc).__name__}: {exc}"

    log_path = _pick_log(entry_dir)
    if log_path is not None:
        target = dest_dir / "run.log"
        target.write_text(_tail_text(log_path), encoding="utf-8")
        record["log"] = target.as_posix()
        record["files"].append(
            {
                "name": log_path.name,
                "size_bytes": log_path.stat().st_size,
                "sha256": sha256_file(log_path),
                "copied": True,
                "dest": target.as_posix(),
                "truncated": log_path.stat().st_size > LOG_TAIL_BYTES,
            }
        )

    for sub in ("input", "output"):
        src_root = entry_dir / sub
        if not src_root.is_dir():
            continue
        for path in sorted(src_root.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(src_root)
            dest = dest_dir / sub / rel
            rec = _copy_bounded(path, dest, max_text_bytes)
            rec["group"] = sub
            record["files"].append(rec)

    # A claimed score is only ever taken from text the entry itself shipped.
    from vqcc.kaggle_client import _extract_claimed_score, _read_notebook_text

    nb_text = _read_notebook_text(nb_path if nb_path else None)
    log_text = log_path.read_text(encoding="utf-8", errors="replace") if log_path else ""
    record["claimed_score"] = _extract_claimed_score(
        str(record.get("title") or ""), nb_text, log_text
    )
    return record


def write_index(out_root: Path, records: Sequence[dict[str, Any]]) -> dict[str, Any]:
    payload = {
        "generated_at_utc": _now(),
        "competition": "google-verifiable-quantum-circuit-compilation",
        "entries": list(records),
        "entry_count": len(records),
        "binary_components": _component_summary(records),
    }
    (out_root / "manifest.json").write_text(
        json.dumps(payload, indent=2, sort_keys=False) + "\n", encoding="utf-8"
    )
    (out_root / "README.md").write_text(render_readme(payload), encoding="utf-8")
    return payload


def _component_summary(records: Sequence[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Group every portfolio binary by SHA-256 to show the real component count."""
    groups: dict[str, list[dict[str, Any]]] = {"invsqrt": [], "dqi": [], "dfthcsos": [], "zip": []}
    for rec in records:
        for f in rec.get("files") or []:
            name = str(f.get("name") or "").lower()
            if name.endswith(".kmb") or name.endswith(".kmx"):
                bucket = "invsqrt" if "invsqrt" in name else ("dqi" if "dqi" in name else "dfthcsos")
            elif name.endswith(".npz"):
                bucket = "dfthcsos"
            elif name.endswith(".zip"):
                bucket = "zip"
            else:
                continue
            groups[bucket].append(
                {
                    "sha256": f.get("sha256"),
                    "name": f.get("name"),
                    "size_bytes": f.get("size_bytes"),
                    "entry": rec.get("ref"),
                    "rank": rec.get("rank"),
                }
            )
    out: dict[str, list[dict[str, Any]]] = {}
    for bucket, rows in groups.items():
        by_sha: dict[str, dict[str, Any]] = {}
        for row in rows:
            sha = str(row.get("sha256") or "")
            slot = by_sha.setdefault(
                sha,
                {
                    "sha256": sha,
                    "name": row.get("name"),
                    "size_bytes": row.get("size_bytes"),
                    "entries": [],
                    "ranks": [],
                },
            )
            slot["entries"].append(row.get("entry"))
            slot["ranks"].append(row.get("rank"))
        out[bucket] = sorted(by_sha.values(), key=lambda r: (-len(r["entries"]), r["sha256"]))
    return out


def render_readme(payload: dict[str, Any]) -> str:
    lines = [
        "# Top-10 Kaggle code entries — downloaded content snapshot",
        "",
        f"Generated `{payload['generated_at_utc']}` by `python -m vqcc.top10_ingest`.",
        "",
        "Source list: the competition's code page sorted by score",
        "(`sortBy=scoreDescending`, `excludeNonAccessedDatasources=true`).",
        "Text files (notebooks, run logs, small JSON/CSV receipts) are copied here so the",
        "study can be read without a runner; portfolio binaries are hash-listed only.",
        "",
        "## Entries",
        "",
        "| Rank | Entry | Claimed | Notebook | Cells | Log | Kept files |",
        "| ---: | :--- | ---: | :--- | ---: | :--- | ---: |",
    ]
    for rec in payload.get("entries") or []:
        kept = sum(1 for f in rec.get("files") or [] if f.get("copied"))
        lines.append(
            "| {rank} | `{ref}` | {claim} | {nb} | {cells} | {log} | {kept} |".format(
                rank=rec.get("rank"),
                ref=rec.get("ref"),
                claim=rec.get("claimed_score") if rec.get("claimed_score") is not None else "—",
                nb="yes" if rec.get("notebook") else "—",
                cells=rec.get("cells") or "—",
                log="yes" if rec.get("log") else "—",
                kept=kept,
            )
        )
    comp = payload.get("binary_components") or {}
    lines += ["", "## Published portfolio components (by SHA-256)", ""]
    for bucket in ("invsqrt", "dqi", "dfthcsos", "zip"):
        rows = comp.get(bucket) or []
        lines.append(f"### `{bucket}` — {len(rows)} unique blob(s)")
        if not rows:
            lines.append("- none published as a raw component in these entries")
            continue
        for row in rows:
            lines.append(
                "- `{sha}` {name} ({size} B) referenced by {n} entr(ies): {refs}".format(
                    sha=str(row.get("sha256"))[:16],
                    name=row.get("name"),
                    size=row.get("size_bytes"),
                    n=len(row.get("entries") or []),
                    refs=", ".join(f"#{r}" for r in row.get("ranks") or []),
                )
            )
    lines += [
        "",
        "## What this does and does not prove",
        "",
        "* A *claimed* score is text the entry shipped (title / log / notebook).",
        "* A **measured** score only ever comes from the official verifier or from a",
        "  Kaggle `COMPLETE` submission; nothing in this folder is a score claim.",
        "",
    ]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--top-dir", default="downloads/top10", help="downloaded kernel tree")
    ap.add_argument("--out-dir", default="analysis/top10_entries", help="git snapshot dir")
    ap.add_argument("--max-text-bytes", type=int, default=DEFAULT_MAX_TEXT_BYTES)
    ap.add_argument("--max-entries", type=int, default=10)
    ap.add_argument(
        "--search-root",
        default="downloads",
        help="fallback tree scanned for kernel-metadata.json when --top-dir is empty",
    )
    args = ap.parse_args(argv)

    top_dir = Path(args.top_dir)
    out_root = Path(args.out_dir)
    search_root = Path(args.search_root) if args.search_root else Path("downloads")
    dirs = _entry_dirs(top_dir, search_root=search_root)[: max(1, args.max_entries)]
    if not dirs:
        print(f"::warning::no downloaded entries under {top_dir}; nothing to ingest")
        return 0
    out_root.mkdir(parents=True, exist_ok=True)
    records = []
    for entry_dir in dirs:
        try:
            rec = ingest_entry(entry_dir, out_root, max_text_bytes=args.max_text_bytes)
        except Exception as exc:  # pragma: no cover - malformed entry
            print(f"::warning::{entry_dir.name}: {type(exc).__name__}: {exc}")
            continue
        records.append(rec)
        print(
            f"[top10] #{rec.get('rank')} {rec.get('ref')} claim={rec.get('claimed_score')} "
            f"files={sum(1 for f in rec['files'] if f.get('copied'))}"
        )
    payload = write_index(out_root, records)
    print(
        f"wrote {payload['entry_count']} entries; unique blobs "
        + ", ".join(f"{k}={len(v)}" for k, v in payload["binary_components"].items())
    )
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
