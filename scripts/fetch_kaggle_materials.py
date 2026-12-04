#!/usr/bin/env python3
"""Downloads the competition dataset, leaderboard, and ALL 10 highest-scoring source code
submissions (notebooks, input/output data, logs, metadata) from Kaggle for
google-verifiable-quantum-circuit-compilation, deduplicating binary assets with zstd
into materials/ so everything syncs cleanly via Git."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tarfile
import traceback
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import zstandard as zstd

COMPETITION = "google-verifiable-quantum-circuit-compilation"
COMPETITION_ID = 161954
TARGET_CODE_URL = (
    "https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/code"
    "?competitionId=161954&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
)

TEXT_EXTS = {
    ".py", ".ipynb", ".json", ".md", ".txt", ".log", ".csv", ".tsv",
    ".yaml", ".yml", ".toml", ".cfg", ".ini", ".sh", ".kmx", ".html",
}
DIRECT_MAX_BYTES = 2 * 1024 * 1024        # 2 MB max for direct uncompressed text/code copy
SINGLE_BLOB_MAX_BYTES = 35 * 1024 * 1024  # 35 MB max per compressed zstd blob (well below GitHub 100MB limit)
TOTAL_MATERIALS_CAP = 72 * 1024 * 1024    # 72 MB total cap in materials/ to stay well below 128MB snapshot cap


def setup_kaggle_auth() -> None:
    """Configure Kaggle authentication from whichever GitHub secret env vars are present.
    Never logs secret values. Removes any empty KAGGLE_* env vars so KaggleApi does not
    treat empty strings as configured credentials."""
    # First remove all empty/whitespace-only KAGGLE_* variables injected by workflow env mapping
    for k in list(os.environ.keys()):
        if k.startswith("KAGGLE_") and not os.environ.get(k, "").strip():
            os.environ.pop(k, None)

    present = sorted(k for k in os.environ.keys() if k.startswith("KAGGLE_"))
    print(f"[auth] Non-empty Kaggle env var names detected: {present}")

    kaggle_dir = Path.home() / ".kaggle"
    kaggle_json_path = kaggle_dir / "kaggle.json"

    # Map KAGGLE_USER -> KAGGLE_USERNAME if needed
    if os.environ.get("KAGGLE_USER") and not os.environ.get("KAGGLE_USERNAME"):
        os.environ["KAGGLE_USERNAME"] = os.environ.pop("KAGGLE_USER").strip()

    for json_var in ("KAGGLE_JSON", "KAGGLE_CREDENTIALS", "KAGGLE_CONFIG", "KAGGLE_AUTH"):
        raw = os.environ.get(json_var, "").strip()
        if raw.startswith("{"):
            kaggle_dir.mkdir(parents=True, exist_ok=True)
            kaggle_json_path.write_text(raw, encoding="utf-8")
            kaggle_json_path.chmod(0o600)
            try:
                parsed = json.loads(raw)
                if parsed.get("username") and not os.environ.get("KAGGLE_USERNAME"):
                    os.environ["KAGGLE_USERNAME"] = str(parsed["username"]).strip()
                if parsed.get("key") and not os.environ.get("KAGGLE_KEY"):
                    os.environ["KAGGLE_KEY"] = str(parsed["key"]).strip()
                if parsed.get("token") and not os.environ.get("KAGGLE_API_TOKEN"):
                    os.environ["KAGGLE_API_TOKEN"] = str(parsed["token"]).strip()
            except Exception:
                pass
            os.environ.pop(json_var, None)
            break

    for tok_var in ("KAGGLE_ACCESS_TOKEN", "KAGGLE_TOKEN"):
        tok = os.environ.pop(tok_var, "").strip()
        if tok and not os.environ.get("KAGGLE_API_TOKEN"):
            if tok.startswith("{"):
                kaggle_dir.mkdir(parents=True, exist_ok=True)
                kaggle_json_path.write_text(tok, encoding="utf-8")
                kaggle_json_path.chmod(0o600)
            elif tok.startswith("KGAT_") or not os.environ.get("KAGGLE_USERNAME"):
                os.environ["KAGGLE_API_TOKEN"] = tok
            elif not os.environ.get("KAGGLE_KEY"):
                os.environ["KAGGLE_KEY"] = tok

    for key_var in ("KAGGLE_API_KEY", "KAGGLE_SECRET"):
        api_key = os.environ.pop(key_var, "").strip()
        if api_key:
            if api_key.startswith("KGAT_") and not os.environ.get("KAGGLE_API_TOKEN"):
                os.environ["KAGGLE_API_TOKEN"] = api_key
            elif not os.environ.get("KAGGLE_KEY"):
                os.environ["KAGGLE_KEY"] = api_key

    # If KAGGLE_KEY itself is actually a KGAT_ v2 token, move it to KAGGLE_API_TOKEN
    kkey = os.environ.get("KAGGLE_KEY", "").strip()
    if kkey.startswith("KGAT_"):
        if not os.environ.get("KAGGLE_API_TOKEN"):
            os.environ["KAGGLE_API_TOKEN"] = kkey
        if not os.environ.get("KAGGLE_USERNAME"):
            os.environ.pop("KAGGLE_KEY", None)

    # Also write ~/.kaggle/access_token if KAGGLE_API_TOKEN is set
    if os.environ.get("KAGGLE_API_TOKEN"):
        kaggle_dir.mkdir(parents=True, exist_ok=True)
        tok_file = kaggle_dir / "access_token"
        tok_file.write_text(os.environ["KAGGLE_API_TOKEN"].strip(), encoding="utf-8")
        tok_file.chmod(0o600)

    final_present = sorted(k for k in os.environ.keys() if k.startswith("KAGGLE_"))
    print(f"[auth] Normalized Kaggle env var names: {final_present}")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def safe_unpack_archives(root_dir: Path) -> None:
    """Unpacks any .zip or .tar.gz archives inside root_dir into sibling *_unpacked/ directories."""
    for archive in list(root_dir.rglob("*")):
        if not archive.is_file():
            continue
        lower = archive.name.lower()
        if lower.endswith(".zip"):
            dest = archive.parent / f"{archive.stem}_unpacked"
            if dest.exists():
                continue
            try:
                with zipfile.ZipFile(archive, "r") as zf:
                    dest.mkdir(parents=True, exist_ok=True)
                    zf.extractall(dest)
                print(f"[unpack] Extracted {archive} -> {dest}")
            except Exception as e:
                print(f"[unpack] Warning: could not unzip {archive}: {e}")
        elif lower.endswith((".tar.gz", ".tgz")):
            stem = archive.name[:-7] if lower.endswith(".tar.gz") else archive.name[:-4]
            dest = archive.parent / f"{stem}_unpacked"
            if dest.exists():
                continue
            try:
                with tarfile.open(archive, "r:gz") as tf:
                    dest.mkdir(parents=True, exist_ok=True)
                    tf.extractall(dest)
                print(f"[unpack] Extracted {archive} -> {dest}")
            except Exception as e:
                print(f"[unpack] Warning: could not untar {archive}: {e}")


def parse_kernel_ref_from_url(url_or_ref: str) -> tuple[str | None, str | None]:
    """Extracts ('owner/slug', scriptVersionId_or_None) from a Kaggle /code/... URL or ref."""
    if not url_or_ref:
        return None, None
    ver_id = None
    m_ver = re.search(r"scriptVersionId=(\d+)", url_or_ref)
    if m_ver:
        ver_id = m_ver.group(1)
    clean = url_or_ref.split("?")[0].split("#")[0].strip("/")
    if clean.startswith("https://www.kaggle.com/"):
        clean = clean[len("https://www.kaggle.com/"):]
    if clean.startswith("code/"):
        clean = clean[len("code/"):]
    parts = [p for p in clean.split("/") if p]
    if len(parts) >= 2 and parts[0] not in ("competitions", "datasets", "models", "discussions"):
        return f"{parts[0]}/{parts[1]}", ver_id
    return None, ver_id


def extract_kernels_from_api_json(obj: Any, out: list[dict[str, Any]]) -> None:
    """Recursively extracts kernel items from Kaggle's internal ListKernels JSON payload."""
    if isinstance(obj, dict):
        # Detect a kernel object in Kaggle's internal ListKernels format
        script_url = obj.get("scriptUrl") or obj.get("currentUrlSlug") or obj.get("url")
        author_obj = obj.get("author")
        title = obj.get("title")
        if script_url and ("/code/" in str(script_url) or isinstance(author_obj, dict)):
            ref, ver_id = parse_kernel_ref_from_url(str(script_url))
            if not ref and isinstance(author_obj, dict) and author_obj.get("userName") and obj.get("currentUrlSlug"):
                ref = f"{author_obj['userName']}/{obj['currentUrlSlug']}"
            if ref:
                out.append({
                    "ref": ref,
                    "title": title,
                    "script_url": script_url,
                    "script_version_id": ver_id or obj.get("scriptVersionId") or obj.get("pinnedKernelVersionId"),
                    "best_public_score": obj.get("bestPublicScore") or obj.get("publicScore") or obj.get("score"),
                    "version_number": (
                        obj.get("bestPublicScoreVersionNumber")
                        or obj.get("pinnedVersionNumber")
                        or obj.get("versionNumber")
                        or obj.get("currentVersionNumber")
                    ),
                    "total_votes": obj.get("totalVotes"),
                    "total_comments": obj.get("totalComments"),
                    "raw": obj,
                })
                return
        for v in obj.values():
            extract_kernels_from_api_json(v, out)
    elif isinstance(obj, list):
        for item in obj:
            extract_kernels_from_api_json(item, out)


def scrape_top_kernels_playwright() -> dict[str, Any]:
    """Uses Playwright Chromium to load TARGET_CODE_URL, capture Kaggle's internal ListKernels
    responses AND rendered DOM cards, and resolve pinned version numbers if any."""
    result: dict[str, Any] = {
        "target_url": TARGET_CODE_URL,
        "captured_requests": [],
        "captured_responses": [],
        "parsed_api_kernels": [],
        "dom_cards": [],
        "resolved_versions": {},
        "error": None,
    }
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
            )
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1440, "height": 2200},
            )
            page = context.new_page()

            def on_request(req):
                if "/api/i/" in req.url and ("Kernel" in req.url or "kernel" in req.url or "Code" in req.url):
                    try:
                        result["captured_requests"].append({
                            "url": req.url,
                            "method": req.method,
                            "post_data": req.post_data,
                        })
                    except Exception:
                        pass

            def on_response(resp):
                if "/api/i/" in resp.url and ("Kernel" in resp.url or "kernel" in resp.url or "Code" in resp.url):
                    try:
                        body = resp.json()
                        result["captured_responses"].append({
                            "url": resp.url,
                            "status": resp.status,
                            "body": body,
                        })
                    except Exception:
                        pass

            page.on("request", on_request)
            page.on("response", on_response)

            print(f"[playwright] Navigating to {TARGET_CODE_URL} ...")
            page.goto(TARGET_CODE_URL, wait_until="domcontentloaded", timeout=60000)
            try:
                page.wait_for_selector('a[href*="/code/"]', timeout=25000)
            except Exception as e:
                print(f"[playwright] wait_for_selector note: {e}")

            page.wait_for_timeout(4000)
            for _ in range(3):
                page.mouse.wheel(0, 1800)
                page.wait_for_timeout(1500)

            dom_cards = page.evaluate(
                """() => {
                    const anchors = Array.from(document.querySelectorAll('a[href*="/code/"]'));
                    const seen = new Set();
                    const items = [];
                    for (const a of anchors) {
                        const href = a.getAttribute('href') || '';
                        if (!href.includes('/code/') || href.endsWith('/comments')) continue;
                        const base = href.split('#')[0];
                        if (seen.has(base)) continue;
                        seen.add(base);
                        let card = a.closest('li') || a.closest('[role="listitem"]') || a.parentElement?.parentElement;
                        items.push({
                            href: href,
                            title_text: (a.innerText || '').trim(),
                            card_text: card ? (card.innerText || '').trim().slice(0, 600) : '',
                        });
                    }
                    return items;
                }"""
            )
            result["dom_cards"] = dom_cards
            print(f"[playwright] Captured {len(result['captured_responses'])} API responses and {len(dom_cards)} DOM links")

            parsed: list[dict[str, Any]] = []
            for resp_entry in result["captured_responses"]:
                if "ListKernels" in resp_entry["url"] or "List" in resp_entry["url"]:
                    extract_kernels_from_api_json(resp_entry["body"], parsed)

            # Deduplicate preserving order
            dedup_parsed: list[dict[str, Any]] = []
            seen_refs: set[str] = set()
            for item in parsed:
                if item["ref"] not in seen_refs:
                    seen_refs.add(item["ref"])
                    dedup_parsed.append(item)
            result["parsed_api_kernels"] = dedup_parsed
            print(f"[playwright] Parsed {len(dedup_parsed)} unique kernels from ListKernels JSON")

            # For top 10, if any has script_version_id without explicit version_number, check page briefly
            for item in dedup_parsed[:10]:
                ref = item["ref"]
                svid = item.get("script_version_id")
                if svid and not item.get("version_number"):
                    check_url = f"https://www.kaggle.com/code/{ref}?scriptVersionId={svid}"
                    try:
                        ver_captured: list[Any] = []
                        def on_ver_resp(r):
                            if "GetKernel" in r.url:
                                try:
                                    ver_captured.append(r.json())
                                except Exception:
                                    pass
                        page.on("response", on_ver_resp)
                        page.goto(check_url, wait_until="domcontentloaded", timeout=30000)
                        page.wait_for_timeout(2500)
                        body_txt = page.inner_text("body")[:3000]
                        m_v = re.search(r"Version\s+(\d+)\s+of\s+(\d+)", body_txt)
                        if m_v:
                            result["resolved_versions"][ref] = {
                                "pinned_version": int(m_v.group(1)),
                                "total_versions": int(m_v.group(2)),
                                "script_version_id": svid,
                            }
                        elif ver_captured:
                            result["resolved_versions"][ref] = {
                                "get_kernel_keys": list(ver_captured[0].keys()) if isinstance(ver_captured[0], dict) else None,
                                "script_version_id": svid,
                            }
                        page.remove_listener("response", on_ver_resp)
                    except Exception as e:
                        print(f"[playwright] Version resolve note for {ref}: {e}")

            browser.close()
    except Exception as e:
        result["error"] = f"{e}\n{traceback.format_exc()}"
        print(f"[playwright] Warning: {result['error']}")
    return result


def scan_code_for_datasources(path: Path) -> tuple[set[str], set[str]]:
    """Scans .ipynb and .py files for kagglehub dataset/kernel references."""
    datasets: set[str] = set()
    kernels: set[str] = set()
    for f in path.rglob("*"):
        if not f.is_file() or f.suffix.lower() not in (".ipynb", ".py"):
            continue
        try:
            txt = f.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for m in re.finditer(r"dataset_download\(\s*['\"]([a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+)['\"]", txt):
            datasets.add(m.group(1))
        for m in re.finditer(r"notebook_output_download\(\s*['\"]([a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+)['\"]", txt):
            kernels.add(m.group(1))
    return datasets, kernels


def pull_kernel_complete(api: Any, ref: str, dest_dir: Path, version_num: int | None = None) -> dict[str, Any]:
    """Pulls a kernel's notebook + metadata + outputs + logs into dest_dir."""
    info: dict[str, Any] = {"ref": ref, "version_requested": version_num, "errors": []}
    nb_dir = dest_dir / "notebook"
    out_dir = dest_dir / "output"
    nb_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    target_ref = f"{ref}/v{version_num}" if version_num else ref
    try:
        api.kernels_pull(target_ref, path=str(nb_dir), metadata=True, quiet=False)
    except Exception as e:
        info["errors"].append(f"kernels_pull({target_ref}): {e}")
        if version_num:
            try:
                api.kernels_pull(ref, path=str(nb_dir), metadata=True, quiet=False)
            except Exception as e2:
                info["errors"].append(f"kernels_pull_fallback({ref}): {e2}")

    try:
        files, _ = api.kernels_output(target_ref, path=str(out_dir), force=True, quiet=False)
        info["output_files"] = [str(Path(p).relative_to(dest_dir)) for p in (files or []) if Path(p).exists()]
    except Exception as e:
        info["errors"].append(f"kernels_output({target_ref}): {e}")
        if version_num:
            try:
                files, _ = api.kernels_output(ref, path=str(out_dir), force=True, quiet=False)
                info["output_files"] = [str(Path(p).relative_to(dest_dir)) for p in (files or []) if Path(p).exists()]
            except Exception as e2:
                info["errors"].append(f"kernels_output_fallback({ref}): {e2}")

    safe_unpack_archives(out_dir)

    meta_path = nb_dir / "kernel-metadata.json"
    if meta_path.exists():
        try:
            info["kernel_metadata"] = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return info


def build_circuit_inventory(raw_root: Path) -> dict[str, Any]:
    """Inspects every .kmb, .kmx, and .npz file in raw_root and builds an instant structural summary."""
    import kickmix

    circuits_by_sha: dict[str, dict[str, Any]] = {}
    npz_by_sha: dict[str, dict[str, Any]] = {}

    for f in sorted(raw_root.rglob("*")):
        if not f.is_file():
            continue
        rel = str(f.relative_to(raw_root))
        suffix = f.suffix.lower()
        if suffix in (".kmb", ".kmx"):
            sha = sha256_file(f)
            if sha not in circuits_by_sha:
                entry: dict[str, Any] = {
                    "sha256": sha,
                    "size_bytes": f.stat().st_size,
                    "paths": [rel],
                }
                try:
                    c = kickmix.Circuit.from_file(str(f))
                    stats = c.operation_statistics()
                    entry.update({
                        "num_qubits": int(c.num_qubits),
                        "num_bits": int(c.num_bits),
                        "reaction_depth": int(c.reaction_depth),
                        "num_instructions": int(stats.num_instructions),
                        "num_toffoli_like": int(stats.num_toffoli_like),
                        "num_t_like": int(stats.num_t_like),
                        "num_z_pow": int(stats.num_z_pow),
                        "num_non_clifford": int(stats.num_non_clifford),
                        "op_counts": {str(k): int(v) for k, v in stats.items()},
                    })
                except Exception as e:
                    entry["parse_error"] = str(e)
                circuits_by_sha[sha] = entry
            else:
                circuits_by_sha[sha]["paths"].append(rel)
        elif suffix == ".npz":
            sha = sha256_file(f)
            if sha not in npz_by_sha:
                entry = {
                    "sha256": sha,
                    "size_bytes": f.stat().st_size,
                    "paths": [rel],
                }
                try:
                    with np.load(f, allow_pickle=False) as data:
                        entry["arrays"] = {
                            k: {"shape": list(data[k].shape), "dtype": str(data[k].dtype)}
                            for k in data.files
                        }
                except Exception as e:
                    entry["parse_error"] = str(e)
                npz_by_sha[sha] = entry
            else:
                npz_by_sha[sha]["paths"].append(rel)

    return {
        "unique_circuits_count": len(circuits_by_sha),
        "unique_npz_count": len(npz_by_sha),
        "circuits": list(circuits_by_sha.values()),
        "npz_files": list(npz_by_sha.values()),
    }


def package_into_materials(raw_root: Path, repo_root: Path) -> None:
    """Packages raw_root into repo_root/materials/ with direct readable text/code/notebooks/logs
    and deduplicated zstd-compressed blobs for binary assets, respecting GitHub & snapshot size caps."""
    materials_dir = repo_root / "materials"
    blobs_dir = materials_dir / "blobs"
    if materials_dir.exists():
        # Preserve top-level JSON reports already written to materials_dir
        for child in list(materials_dir.iterdir()):
            if child.is_dir():
                shutil.rmtree(child)
    materials_dir.mkdir(parents=True, exist_ok=True)
    blobs_dir.mkdir(parents=True, exist_ok=True)

    # Compute current bytes in materials_dir
    total_bytes = sum(p.stat().st_size for p in materials_dir.rglob("*") if p.is_file())

    all_files: list[Path] = []
    for p in sorted(raw_root.rglob("*")):
        if not p.is_file():
            continue
        # Skip raw .zip/.tar.gz if we already unpacked them into *_unpacked/ to avoid storing twice!
        lower = p.name.lower()
        if lower.endswith(".zip") and (p.parent / f"{p.stem}_unpacked").exists():
            continue
        if lower.endswith((".tar.gz", ".tgz")):
            stem = p.name[:-7] if lower.endswith(".tar.gz") else p.name[:-4]
            if (p.parent / f"{stem}_unpacked").exists():
                continue
        all_files.append(p)

    def priority_key(p: Path) -> tuple[int, int, str]:
        rel = str(p.relative_to(raw_root))
        sz = p.stat().st_size
        ext = p.suffix.lower()
        if ext in TEXT_EXTS and sz <= DIRECT_MAX_BYTES:
            return (0, sz, rel)
        if "verifiers" in rel:
            return (1, sz, rel)
        if rel.startswith("top10/"):
            return (2, sz, rel)
        if rel.startswith("datasources/"):
            return (3, sz, rel)
        if "sample_submission" in rel:
            return (4, sz, rel)
        return (5, sz, rel)

    all_files.sort(key=priority_key)

    cctx = zstd.ZstdCompressor(level=15)
    sha_to_blob_rel: dict[str, str] = {}
    manifest_entries: list[dict[str, Any]] = []

    for p in all_files:
        rel = str(p.relative_to(raw_root))
        sz = p.stat().st_size
        sha = sha256_file(p)
        ext = p.suffix.lower()
        entry: dict[str, Any] = {
            "rel_path": rel,
            "size_bytes": sz,
            "sha256": sha,
        }

        if ext in TEXT_EXTS and sz <= DIRECT_MAX_BYTES and (total_bytes + sz) < TOTAL_MATERIALS_CAP:
            dest = materials_dir / "files" / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
            total_bytes += sz
            entry["stored_direct"] = str(dest.relative_to(repo_root))
        elif sha in sha_to_blob_rel:
            entry["stored_blob"] = sha_to_blob_rel[sha]
        else:
            blob_name = f"{sha[:24]}.zst"
            blob_path = blobs_dir / blob_name
            with open(p, "rb") as fh_in, open(blob_path, "wb") as fh_out:
                cctx.copy_stream(fh_in, fh_out)
            comp_sz = blob_path.stat().st_size
            if comp_sz <= SINGLE_BLOB_MAX_BYTES and (total_bytes + comp_sz) < TOTAL_MATERIALS_CAP:
                total_bytes += comp_sz
                blob_rel = str(blob_path.relative_to(repo_root))
                sha_to_blob_rel[sha] = blob_rel
                entry["stored_blob"] = blob_rel
                entry["compressed_bytes"] = comp_sz
            else:
                blob_path.unlink(missing_ok=True)
                entry["omitted_reason"] = f"compressed_bytes={comp_sz}, cumulative={total_bytes}"
                print(f"[package] Omitted oversized blob for {rel} (compressed={comp_sz} bytes)")

        manifest_entries.append(entry)

    manifest = {
        "total_files_indexed": len(manifest_entries),
        "unique_blobs_stored": len(sha_to_blob_rel),
        "total_materials_bytes": total_bytes,
        "files": manifest_entries,
    }
    (materials_dir / "MANIFEST.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(
        f"[package] Packaged {len(manifest_entries)} files "
        f"({len(sha_to_blob_rel)} unique zstd blobs, {total_bytes / (1024*1024):.2f} MB total) into {materials_dir}"
    )


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    materials_dir = repo_root / "materials"
    materials_dir.mkdir(parents=True, exist_ok=True)
    raw_root = Path("/tmp/kaggle_raw")
    if raw_root.exists():
        shutil.rmtree(raw_root)
    raw_root.mkdir(parents=True, exist_ok=True)

    setup_kaggle_auth()

    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    print("[kaggle] Authenticated successfully.")

    # 1. Leaderboard & existing submissions
    try:
        lb = api.competition_leaderboard_view(COMPETITION, page_size=50) or []
        lb_data = [
            {
                "team_id": getattr(x, "team_id", None),
                "team_name": getattr(x, "team_name", None),
                "submission_date": str(getattr(x, "submission_date", "")),
                "score": getattr(x, "score", None),
            }
            for x in lb if x is not None
        ]
        (materials_dir / "leaderboard_top50.json").write_text(json.dumps(lb_data, indent=2), encoding="utf-8")
        print(f"[kaggle] Top 5 leaderboard scores: {lb_data[:5]}")
    except Exception as e:
        print(f"[kaggle] Leaderboard fetch warning: {e}")

    try:
        subs = api.competition_submissions(COMPETITION) or []
        subs_data = [
            {
                "ref": getattr(s, "ref", None),
                "date": str(getattr(s, "date", "")),
                "description": getattr(s, "description", None),
                "status": str(getattr(s, "status", "")),
                "public_score": getattr(s, "public_score", None),
                "private_score": getattr(s, "private_score", None),
                "file_name": getattr(s, "file_name", None),
            }
            for s in subs if s is not None
        ]
        (materials_dir / "my_submissions.json").write_text(json.dumps(subs_data, indent=2), encoding="utf-8")
        print(f"[kaggle] Existing submissions on account: {len(subs_data)}")
    except Exception as e:
        print(f"[kaggle] Submissions fetch warning: {e}")

    # 2. Download official competition data (verifiers/, sample_submission/, etc.)
    comp_dir = raw_root / "competition_data"
    comp_dir.mkdir(parents=True, exist_ok=True)
    print(f"[kaggle] Downloading competition data for {COMPETITION} ...")
    try:
        api.competition_download_files(COMPETITION, path=str(comp_dir), force=True, quiet=False, unzip=True)
        safe_unpack_archives(comp_dir)
    except Exception as e:
        print(f"[kaggle] competition_download_files warning: {e}")
        try:
            import kagglehub
            dl_path = kagglehub.competition_download(COMPETITION)
            print(f"[kagglehub] Downloaded competition data to {dl_path}")
            shutil.copytree(dl_path, comp_dir, dirs_exist_ok=True)
            safe_unpack_archives(comp_dir)
        except Exception as e2:
            print(f"[kagglehub] competition_download warning: {e2}")

    # 3. Discover EXACT top 10 highest-scoring code submissions via Playwright + Kaggle API
    pw_info = scrape_top_kernels_playwright()
    (materials_dir / "playwright_discovery.json").write_text(
        json.dumps(
            {
                "target_url": pw_info["target_url"],
                "parsed_api_kernels": [
                    {k: v for k, v in item.items() if k != "raw"}
                    for item in pw_info["parsed_api_kernels"]
                ],
                "dom_cards": pw_info["dom_cards"][:30],
                "resolved_versions": pw_info["resolved_versions"],
                "error": pw_info["error"],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    api_kernels = api.kernels_list(competition=COMPETITION, sort_by="scoreDescending", page_size=50) or []
    api_kernels_data: list[dict[str, Any]] = []
    api_by_ref: dict[str, dict[str, Any]] = {}
    for k in api_kernels:
        if k is None:
            continue
        item = {
            "ref": getattr(k, "ref", None),
            "title": getattr(k, "title", None),
            "author": getattr(k, "author", None),
            "current_version_number": getattr(k, "current_version_number", None),
            "last_run_time": str(getattr(k, "last_run_time", "")),
            "total_votes": getattr(k, "total_votes", None),
            "competition_data_sources": list(getattr(k, "competition_data_sources", []) or []),
            "dataset_data_sources": list(getattr(k, "dataset_data_sources", []) or []),
            "kernel_data_sources": list(getattr(k, "kernel_data_sources", []) or []),
            "model_data_sources": list(getattr(k, "model_data_sources", []) or []),
        }
        item["has_datasources"] = bool(
            item["competition_data_sources"]
            or item["dataset_data_sources"]
            or item["kernel_data_sources"]
            or item["model_data_sources"]
        )
        api_kernels_data.append(item)
        if item["ref"]:
            api_by_ref[item["ref"]] = item

    (materials_dir / "api_kernels_score_desc.json").write_text(
        json.dumps(api_kernels_data, indent=2), encoding="utf-8"
    )

    # Build ordered top 10 list from Playwright ListKernels (primary), or DOM cards, or API fallback
    top10_entries: list[dict[str, Any]] = []
    seen_top: set[str] = set()

    for item in pw_info["parsed_api_kernels"]:
        ref = item["ref"]
        if ref not in seen_top:
            seen_top.add(ref)
            top10_entries.append({
                "ref": ref,
                "source": "playwright_list_kernels",
                "best_public_score": item.get("best_public_score"),
                "version_number": item.get("version_number")
                or pw_info["resolved_versions"].get(ref, {}).get("pinned_version"),
                "script_version_id": item.get("script_version_id"),
                "title": item.get("title"),
            })
        if len(top10_entries) == 10:
            break

    if len(top10_entries) < 10:
        for card in pw_info["dom_cards"]:
            ref, svid = parse_kernel_ref_from_url(card.get("href", ""))
            if ref and ref not in seen_top:
                seen_top.add(ref)
                top10_entries.append({
                    "ref": ref,
                    "source": "playwright_dom",
                    "best_public_score": None,
                    "version_number": pw_info["resolved_versions"].get(ref, {}).get("pinned_version"),
                    "script_version_id": svid,
                    "title": card.get("title_text"),
                    "card_text": card.get("card_text"),
                })
            if len(top10_entries) == 10:
                break

    if len(top10_entries) < 10:
        for item in api_kernels_data:
            ref = item["ref"]
            if ref and item["has_datasources"] and ref not in seen_top:
                seen_top.add(ref)
                top10_entries.append({
                    "ref": ref,
                    "source": "kaggle_api_filtered",
                    "best_public_score": None,
                    "version_number": item.get("current_version_number"),
                    "title": item.get("title"),
                })
            if len(top10_entries) == 10:
                break

    print(f"[top10] Selected {len(top10_entries)} top submissions:")
    for idx, entry in enumerate(top10_entries, 1):
        print(f"  #{idx:02d}: {entry['ref']} | score={entry.get('best_public_score')} | ver={entry.get('version_number')}")

    # 4. Pull ALL 10 top kernels (latest + pinned best version if distinct)
    datasets_to_fetch: set[str] = set()
    kernels_to_fetch: set[str] = set()

    for idx, entry in enumerate(top10_entries, 1):
        ref = entry["ref"]
        safe_slug = ref.replace("/", "__")
        k_root = raw_root / "top10" / f"rank_{idx:02d}_{safe_slug}"
        k_root.mkdir(parents=True, exist_ok=True)

        print(f"[top10] Pulling #{idx:02d} {ref} (latest) ...")
        latest_info = pull_kernel_complete(api, ref, k_root / "latest", version_num=None)
        entry["latest_pull"] = latest_info

        cur_ver = api_by_ref.get(ref, {}).get("current_version_number")
        best_ver = entry.get("version_number")
        try:
            best_ver_int = int(best_ver) if best_ver is not None else None
        except Exception:
            best_ver_int = None

        if best_ver_int and cur_ver and best_ver_int != int(cur_ver):
            print(f"[top10] Also pulling #{idx:02d} {ref} pinned best version v{best_ver_int} (current=v{cur_ver}) ...")
            best_info = pull_kernel_complete(api, ref, k_root / f"best_v{best_ver_int}", version_num=best_ver_int)
            entry["best_version_pull"] = best_info

        # Gather referenced datasources from metadata and code
        for pull_key in ("latest_pull", "best_version_pull"):
            meta = entry.get(pull_key, {}).get("kernel_metadata", {})
            for ds in meta.get("dataset_sources") or []:
                datasets_to_fetch.add(ds)
            for ks in meta.get("kernel_sources") or []:
                if ks != ref:
                    kernels_to_fetch.add(ks)

        code_ds, code_ks = scan_code_for_datasources(k_root)
        datasets_to_fetch.update(code_ds)
        kernels_to_fetch.update(k for k in code_ks if k != ref)

    (materials_dir / "top10_summary.json").write_text(json.dumps(top10_entries, indent=2), encoding="utf-8")

    # 5. Recursively fetch referenced input kernels and input datasets (up to depth 2)
    fetched_kernels: set[str] = {e["ref"] for e in top10_entries}
    fetched_datasets: set[str] = set()
    datasource_report: dict[str, Any] = {"datasets": {}, "kernels": {}}

    for depth in range(1, 3):
        pending_kernels = sorted(kernels_to_fetch - fetched_kernels)
        for ks in pending_kernels:
            fetched_kernels.add(ks)
            safe_ks = ks.replace("/", "__")
            ks_dir = raw_root / "datasources" / "kernels" / safe_ks
            print(f"[datasources][depth={depth}] Pulling input kernel {ks} ...")
            info = pull_kernel_complete(api, ks, ks_dir)
            datasource_report["kernels"][ks] = info
            meta = info.get("kernel_metadata", {})
            for ds in meta.get("dataset_sources") or []:
                datasets_to_fetch.add(ds)
            for sub_ks in meta.get("kernel_sources") or []:
                kernels_to_fetch.add(sub_ks)
            code_ds, code_ks = scan_code_for_datasources(ks_dir)
            datasets_to_fetch.update(code_ds)
            kernels_to_fetch.update(code_ks)

        pending_datasets = sorted(datasets_to_fetch - fetched_datasets)
        for ds in pending_datasets:
            fetched_datasets.add(ds)
            safe_ds = ds.replace("/", "__")
            ds_dir = raw_root / "datasources" / "datasets" / safe_ds
            ds_dir.mkdir(parents=True, exist_ok=True)
            print(f"[datasources][depth={depth}] Downloading input dataset {ds} ...")
            ds_info: dict[str, Any] = {"dataset": ds, "errors": []}
            try:
                api.dataset_metadata(ds, path=str(ds_dir))
            except Exception as e:
                ds_info["errors"].append(f"dataset_metadata: {e}")
            try:
                api.dataset_download_files(ds, path=str(ds_dir), force=True, quiet=False, unzip=True)
                safe_unpack_archives(ds_dir)
            except Exception as e:
                ds_info["errors"].append(f"dataset_download_files: {e}")
            ds_info["files"] = [
                {"path": str(p.relative_to(ds_dir)), "size_bytes": p.stat().st_size}
                for p in sorted(ds_dir.rglob("*")) if p.is_file()
            ]
            datasource_report["datasets"][ds] = ds_info

    (materials_dir / "datasources_summary.json").write_text(
        json.dumps(datasource_report, indent=2), encoding="utf-8"
    )

    # 6. Build instant circuit & npz inventory across all downloaded files
    print("[inventory] Building circuit & factorization inventory ...")
    inventory = build_circuit_inventory(raw_root)
    (materials_dir / "CIRCUIT_INVENTORY.json").write_text(json.dumps(inventory, indent=2), encoding="utf-8")
    print(
        f"[inventory] Found {inventory['unique_circuits_count']} unique circuits and "
        f"{inventory['unique_npz_count']} unique .npz files."
    )

    # 7. Package everything cleanly into materials/
    package_into_materials(raw_root, repo_root)


if __name__ == "__main__":
    main()
