#!/usr/bin/env python3
"""
Size-guarded, fast GitHub Actions runner for Kaggle operations on:
  google-verifiable-quantum-circuit-compilation (competitionId=161954)
"""

import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.parse
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import requests

COMP_SLUG = "google-verifiable-quantum-circuit-compilation"
COMP_ID = 161954
CODE_URL = (
    f"https://www.kaggle.com/competitions/{COMP_SLUG}/code"
    f"?competitionId={COMP_ID}&sortBy=scoreDescending&excludeNonAccessedDatasources=true"
)
REPO_ROOT = Path(__file__).resolve().parent.parent
WORK_RAW = Path("/tmp/vqcc_work_raw")

KEY_UPSTREAM_OUTPUT_KERNELS = {
    "ozertuu/google-quantum-ai-vqcc-33-62344-sota-apex",
    "goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285",
    "atakanaldemir/qcc-cost-surface-and-phase-checks",
    "jinusun/vqcc-lb-33-62344-slack-step-kink-audit",
    "goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62344",
    "maoxin123/qcc-33-328-36-qubit-invsqrt-at-60-566",
    "maoxin123/qcc-33-314-37-qubit-invsqrt-at-60-639",
    "maoxin123/qcc-28-24-4-022-toffoli-chemistry-loaders",
    "konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051",
}


def log(msg: str) -> None:
    print(f"[gh_kaggle] {msg}", flush=True)


def run_cmd(
    cmd: List[str],
    cwd: Optional[Path] = None,
    check: bool = False,
    timeout: int = 600,
) -> subprocess.CompletedProcess:
    log(f"RUN: {' '.join(cmd)}")
    proc = subprocess.run(
        cmd,
        cwd=str(cwd or REPO_ROOT),
        text=True,
        capture_output=True,
        timeout=timeout,
    )
    if proc.stdout:
        print(proc.stdout[:2500])
    if proc.stderr:
        print(proc.stderr[:2500], file=sys.stderr)
    if check and proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(cmd)}")
    return proc


def setup_kaggle_auth() -> bool:
    """Configure Kaggle credentials safely if present."""
    kaggle_dir = Path.home() / ".kaggle"
    kaggle_dir.mkdir(parents=True, exist_ok=True)

    env_presence = {
        k: bool(os.environ.get(k, "").strip())
        for k in [
            "KAGGLE_USERNAME",
            "KAGGLE_KEY",
            "KAGGLE_API_TOKEN",
            "KAGGLE_TOKEN",
            "KAGGLE_JSON",
            "KAGGLE_CONFIG",
            "KAGGLE_CREDENTIALS",
        ]
    }
    log(f"Secret env presence: {json.dumps(env_presence)}")

    for json_var in ["KAGGLE_JSON", "KAGGLE_CONFIG", "KAGGLE_CREDENTIALS"]:
        raw = os.environ.get(json_var, "").strip()
        if not raw:
            continue
        if raw.startswith("{"):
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
        elif raw.startswith("KGAT_") and not os.environ.get("KAGGLE_API_TOKEN"):
            os.environ["KAGGLE_API_TOKEN"] = raw

    if os.environ.get("KAGGLE_TOKEN", "").strip() and not os.environ.get("KAGGLE_API_TOKEN", "").strip():
        os.environ["KAGGLE_API_TOKEN"] = os.environ["KAGGLE_TOKEN"].strip()

    k_key = os.environ.get("KAGGLE_KEY", "").strip()
    k_user = os.environ.get("KAGGLE_USERNAME", "").strip()
    if k_key.startswith("KGAT_") and not os.environ.get("KAGGLE_API_TOKEN", "").strip():
        os.environ["KAGGLE_API_TOKEN"] = k_key

    has_auth = False
    if k_user and k_key and not k_key.startswith("KGAT_"):
        kj = kaggle_dir / "kaggle.json"
        kj.write_text(json.dumps({"username": k_user, "key": k_key}))
        kj.chmod(0o600)
        has_auth = True

    api_tok = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if api_tok:
        at = kaggle_dir / "access_token"
        at.write_text(api_tok)
        at.chmod(0o600)
        has_auth = True

    log(f"Kaggle credentials present: {has_auth}")
    if has_auth:
        run_cmd(["kaggle", "--version"])
    return has_auth


class KagglePublicDownloader:
    def __init__(self, has_auth: bool) -> None:
        self.has_auth = has_auth
        self.sess = requests.Session()
        self.sess.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
                ),
                "Accept": "application/json, text/plain, */*",
            }
        )
        api_tok = os.environ.get("KAGGLE_API_TOKEN", "").strip()
        k_user = os.environ.get("KAGGLE_USERNAME", "").strip()
        k_key = os.environ.get("KAGGLE_KEY", "").strip()
        self.auth_sess = requests.Session()
        self.auth_sess.headers.update({"User-Agent": "kaggle-api/1.8"})
        if api_tok:
            self.auth_sess.headers["Authorization"] = f"Bearer {api_tok}"
        elif k_user and k_key:
            self.auth_sess.auth = (k_user, k_key)

        self.xsrf_token: Optional[str] = None
        self.skipped_large: List[Dict[str, Any]] = []
        self._init_xsrf()

    def _init_xsrf(self) -> None:
        try:
            self.sess.get(CODE_URL, timeout=30)
            xsrf = self.sess.cookies.get("XSRF-TOKEN")
            if xsrf:
                self.xsrf_token = urllib.parse.unquote(xsrf)
        except Exception as exc:
            log(f"Warning _init_xsrf: {exc}")

    def post_web_api(self, endpoint: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        url = f"https://www.kaggle.com/api/i/{endpoint}"
        headers = {"Content-Type": "application/json"}
        if self.xsrf_token:
            headers["X-XSRF-TOKEN"] = self.xsrf_token
        try:
            r = self.sess.post(url, headers=headers, json=payload, timeout=45)
            if r.status_code == 200:
                return r.json()
            log(f"POST {endpoint} -> HTTP {r.status_code}")
        except Exception as exc:
            log(f"Error POST {endpoint}: {exc}")
        return None

    def get_v1(self, path: str, params: Optional[Dict[str, Any]] = None) -> Optional[Any]:
        url = f"https://www.kaggle.com/api/v1/{path.lstrip('/')}"
        for s in ([self.auth_sess, self.sess] if self.has_auth else [self.sess]):
            try:
                r = s.get(url, params=params, timeout=45)
                if r.status_code == 200:
                    return r.json()
            except Exception:
                pass
        return None

    def download_url_guarded(self, url: str, dest: Path, max_mb: int = 80, label: str = "") -> bool:
        """Stream download with strict max_mb guard so runner disk never fills up."""
        dest.parent.mkdir(parents=True, exist_ok=True)
        max_bytes = max_mb * 1024 * 1024
        for s in ([self.auth_sess, self.sess] if (self.has_auth and "kaggle.com/api/v1/" in url) else [self.sess]):
            try:
                with s.get(url, stream=True, timeout=120, allow_redirects=True) as r:
                    if r.status_code != 200:
                        continue
                    cl = r.headers.get("Content-Length")
                    if cl and int(cl) > max_bytes:
                        sz_mb = int(cl) / (1024 * 1024)
                        log(f"SKIP large download ({sz_mb:.1f} MB > {max_mb} MB): {label or dest.name}")
                        self.skipped_large.append({"label": label or str(dest), "size_mb": round(sz_mb, 2)})
                        return False
                    total = 0
                    with open(dest, "wb") as f:
                        for chunk in r.iter_content(chunk_size=256 * 1024):
                            if not chunk:
                                continue
                            total += len(chunk)
                            if total > max_bytes:
                                log(f"ABORT stream > {max_mb} MB: {label or dest.name}")
                                self.skipped_large.append({"label": label or str(dest), "aborted_at_mb": max_mb})
                                f.close()
                                dest.unlink(missing_ok=True)
                                return False
                            f.write(chunk)
                    return True
            except Exception as exc:
                dest.unlink(missing_ok=True)
                log(f"Download error ({label or dest.name}): {exc}")
        return False

    def pull_kernel_complete(
        self,
        ref: str,
        code_dir: Path,
        out_dir: Path,
        script_version_id: Optional[int] = None,
        download_outputs: bool = True,
        max_output_file_mb: int = 60,
    ) -> Dict[str, Any]:
        code_dir.mkdir(parents=True, exist_ok=True)
        out_dir.mkdir(parents=True, exist_ok=True)
        user_name, slug = ref.split("/", 1)
        got_code = False
        got_outputs = 0
        got_log = False

        # 1. REST v1 kernels/pull
        pull_json = self.get_v1("kernels/pull", {"user_name": user_name, "kernel_slug": slug})
        if isinstance(pull_json, dict):
            (code_dir / "v1_pull_metadata.json").write_text(
                json.dumps({k: v for k, v in pull_json.items() if k != "blob"}, indent=2)
            )
            blob = pull_json.get("blob") or {}
            source = blob.get("source")
            lang = (blob.get("language") or "python").lower()
            ktype = (blob.get("kernelType") or "notebook").lower()
            ext = ".ipynb" if ("notebook" in ktype or (isinstance(source, str) and source.lstrip().startswith("{"))) else (
                ".py" if "python" in lang else ".txt"
            )
            if isinstance(source, str) and source:
                (code_dir / f"{slug}{ext}").write_text(source)
                got_code = True
            if not script_version_id and blob.get("scriptVersionId"):
                script_version_id = int(blob["scriptVersionId"])

        # 2. Web API GetKernel
        if not got_code or not script_version_id:
            gk = self.post_web_api(
                "kernels.KernelsService/GetKernel",
                {"userName": user_name, "kernelSlug": slug},
            )
            if isinstance(gk, dict):
                blob = gk.get("kernelBlob") or {}
                if not script_version_id:
                    cand = (
                        gk.get("kernel", {}).get("currentVersionId")
                        or gk.get("kernel", {}).get("pinnedVersionId")
                        or blob.get("scriptVersionId")
                    )
                    if cand:
                        script_version_id = int(cand)
                if not got_code and isinstance(blob.get("source"), str) and blob["source"]:
                    ext = ".ipynb" if blob["source"].lstrip().startswith("{") else ".py"
                    (code_dir / f"{slug}{ext}").write_text(blob["source"])
                    got_code = True

        # 3. Direct scriptcontent download fallback
        if not got_code and script_version_id:
            dl_url = f"https://www.kaggle.com/kernels/scriptcontent/{script_version_id}/download"
            tmp_src = code_dir / "_src.tmp"
            if self.download_url_guarded(dl_url, tmp_src, max_mb=25, label=f"src:{ref}"):
                head = tmp_src.read_bytes()[:64].lstrip()
                ext = ".ipynb" if head.startswith(b"{") else ".py"
                tmp_src.rename(code_dir / f"{slug}{ext}")
                got_code = True

        # 4. Logs + Outputs via REST v1 kernels/output
        out_json = self.get_v1("kernels/output", {"user_name": user_name, "kernel_slug": slug})
        if isinstance(out_json, dict):
            log_data = out_json.get("log")
            if log_data:
                (out_dir / f"{slug}.log").write_text(
                    log_data if isinstance(log_data, str) else json.dumps(log_data, indent=2)
                )
                got_log = True
            if download_outputs:
                for fitem in out_json.get("files") or []:
                    fname = fitem.get("fileName") or fitem.get("name") or ""
                    furl = fitem.get("url")
                    if not fname or not furl:
                        continue
                    # Skip rendered HTML/PNG artifacts to keep bundle lean
                    if fname.startswith("__results__") or fname.endswith((".html", ".png", ".jpg")):
                        continue
                    target = out_dir / fname.lstrip("/")
                    if self.download_url_guarded(
                        furl, target, max_mb=max_output_file_mb, label=f"out:{ref}/{fname}"
                    ):
                        got_outputs += 1

        # 5. Web API fallback for logs & output files
        if script_version_id:
            if not got_log:
                so = self.post_web_api(
                    "kernels.KernelsService/ListKernelSessionOutput",
                    {"scriptVersionId": int(script_version_id), "pageSize": 100},
                )
                if isinstance(so, dict) and so.get("log"):
                    (out_dir / f"{slug}.log").write_text(
                        so["log"] if isinstance(so["log"], str) else json.dumps(so["log"], indent=2)
                    )
                    got_log = True

            if download_outputs and got_outputs == 0:
                kf = self.post_web_api(
                    "kernels.KernelsService/ListKernelFiles",
                    {"scriptVersionId": int(script_version_id), "pageSize": 100},
                )
                if isinstance(kf, dict):
                    (out_dir / "web_kernel_files.json").write_text(json.dumps(kf, indent=2))
                    for item in kf.get("files") or []:
                        fname = item.get("fileName") or item.get("name") or ""
                        if not fname or fname.startswith("__results__") or fname.endswith((".html", ".png")):
                            continue
                        furl = item.get("url") or item.get("downloadUrl")
                        if not furl:
                            act = self.post_web_api(
                                "kernels.KernelsService/GetKernelFileActionUrl",
                                {"scriptVersionId": int(script_version_id), "fileName": fname},
                            )
                            if isinstance(act, dict):
                                furl = act.get("url") or act.get("actionUrl")
                        if furl and self.download_url_guarded(
                            furl, out_dir / fname.lstrip("/"), max_mb=max_output_file_mb, label=f"out:{ref}/{fname}"
                        ):
                            got_outputs += 1

        log(f"Kernel {ref} (v={script_version_id}): code={got_code}, log={got_log}, outputs={got_outputs}")
        return {
            "ref": ref,
            "scriptVersionId": script_version_id,
            "got_code": got_code,
            "got_log": got_log,
            "output_files_count": got_outputs,
            "code_files": [str(p.relative_to(code_dir)) for p in sorted(code_dir.rglob("*")) if p.is_file()],
            "output_files": [str(p.relative_to(out_dir)) for p in sorted(out_dir.rglob("*")) if p.is_file()],
        }

    def download_public_dataset_guarded(self, ds_ref: str, dest_dir: Path, max_zip_mb: int = 120) -> bool:
        """Download public Kaggle dataset via REST v1 zip with strict size guard (no double caching)."""
        dest_dir.mkdir(parents=True, exist_ok=True)
        # First record dataset file list metadata if available via v1
        files_meta = self.get_v1(f"datasets/list/{ds_ref}")
        if files_meta:
            (dest_dir / "_dataset_files_meta.json").write_text(json.dumps(files_meta, indent=2))

        zip_tmp = dest_dir / "_dl.zip"
        v1_url = f"https://www.kaggle.com/api/v1/datasets/download/{ds_ref}"
        if self.download_url_guarded(v1_url, zip_tmp, max_mb=max_zip_mb, label=f"dataset:{ds_ref}"):
            try:
                with zipfile.ZipFile(zip_tmp, "r") as z:
                    manifest = [{"name": zi.filename, "size": zi.file_size} for zi in z.infolist()]
                    (dest_dir / "_zip_manifest.json").write_text(json.dumps(manifest, indent=2))
                    total_unpacked = 0
                    for zi in z.infolist():
                        if zi.is_dir():
                            continue
                        # Guard individual huge uncompressed files (> 120 MB)
                        if zi.file_size > 120 * 1024 * 1024:
                            log(f"Skipping huge member {zi.filename} ({zi.file_size/1e6:.1f} MB) in {ds_ref}")
                            continue
                        total_unpacked += zi.file_size
                        if total_unpacked > 250 * 1024 * 1024:
                            log(f"Stopping extraction of {ds_ref} at 250 MB unpacked")
                            break
                        z.extract(zi, dest_dir)
                zip_tmp.unlink(missing_ok=True)
                log(f"Extracted dataset {ds_ref} ({total_unpacked / (1024*1024):.2f} MB unpacked)")
                return True
            except Exception as exc:
                log(f"Unzip warning for {ds_ref}: {exc}")
                zip_tmp.unlink(missing_ok=True)
        return False


def download_arxiv_paper(dl: KagglePublicDownloader, info_dir: Path) -> None:
    paper_dir = info_dir / "paper_2610_23832"
    paper_dir.mkdir(parents=True, exist_ok=True)
    eprint_tar = paper_dir / "eprint.tar.gz"
    if dl.download_url_guarded("https://arxiv.org/e-print/2610.23832", eprint_tar, max_mb=25, label="arXiv:2610.23832"):
        try:
            with tarfile.open(eprint_tar, "r:*") as tf:
                for m in tf.getmembers():
                    if m.isfile() and m.name.endswith((".tex", ".bib", ".sty", ".bbl", ".md", ".txt")):
                        tf.extract(m, paper_dir)
            eprint_tar.unlink(missing_ok=True)
            log("Extracted arXiv:2610.23832 LaTeX (.tex/.bib) files!")
        except Exception as exc:
            log(f"arXiv extract note: {exc}")


def run_download_all(has_auth: bool) -> None:
    dl = KagglePublicDownloader(has_auth=has_auth)
    info_dir = REPO_ROOT / "kaggle_info"
    info_dir.mkdir(parents=True, exist_ok=True)

    if WORK_RAW.exists():
        shutil.rmtree(WORK_RAW)
    WORK_RAW.mkdir(parents=True, exist_ok=True)

    # 1. Official metric code: metric/google-quantum-ai-metric
    log("=== 1. Fetching official metric: metric/google-quantum-ai-metric ===")
    metric_dir = info_dir / "official_metric"
    dl.pull_kernel_complete(
        "metric/google-quantum-ai-metric",
        metric_dir / "code",
        metric_dir / "output",
        download_outputs=False,
    )

    # 2. Companion paper arXiv:2610.23832 LaTeX source
    log("=== 2. Fetching arXiv:2610.23832 LaTeX source ===")
    download_arxiv_paper(dl, info_dir)

    # 3. Official starter kit dataset (sohier/verifiable-circuit-compilation-starter-kit)
    log("=== 3. Fetching starter kit dataset ===")
    starter_dir = WORK_RAW / "starter_kit"
    dl.download_public_dataset_guarded(
        "sohier/verifiable-circuit-compilation-starter-kit",
        starter_dir / "sohier__verifiable-circuit-compilation-starter-kit",
        max_zip_mb=150,
    )

    # Search for any public mirror of verifiers / dfthcsos inputs
    found_ds: List[str] = []
    for q in ["verifiable-circuit-compilation", "vqcc verifiers", "dfthcsos"]:
        res = dl.get_v1("datasets/list", {"search": q})
        if isinstance(res, list):
            for item in res:
                rname = item.get("ref")
                if rname and rname not in found_ds:
                    found_ds.append(rname)
    (info_dir / "discovered_public_datasets.json").write_text(json.dumps(found_ds, indent=2))
    for ds_ref in found_ds:
        if any(k in ds_ref.lower() for k in ["verifier", "dfthcsos", "sample-submission", "baseline"]):
            if ds_ref != "sohier/verifiable-circuit-compilation-starter-kit":
                dl.download_public_dataset_guarded(
                    ds_ref, starter_dir / ds_ref.replace("/", "__"), max_zip_mb=80
                )

    # 4. Official competition data if authenticated
    if has_auth:
        log("=== 4. Authenticated competition dataset download ===")
        comp_dl = WORK_RAW / "competition_data"
        comp_dl.mkdir(parents=True, exist_ok=True)
        p = run_cmd(["kaggle", "competitions", "download", "-c", COMP_SLUG, "-p", str(comp_dl)])
        if p.returncode == 0:
            for zf in list(comp_dl.glob("*.zip")):
                with zipfile.ZipFile(zf, "r") as z:
                    manifest = [{"name": zi.filename, "size": zi.file_size} for zi in z.infolist()]
                    (info_dir / "competition_zip_manifest.json").write_text(json.dumps(manifest, indent=2))
                    for zi in z.infolist():
                        if zi.is_dir() or zi.filename.endswith((".so", ".pdf")):
                            continue
                        z.extract(zi, comp_dl)
                zf.unlink()
        subs_p = run_cmd(["kaggle", "competitions", "submissions", "-c", COMP_SLUG, "-v"])
        if subs_p.stdout:
            (info_dir / "my_submissions.csv").write_text(subs_p.stdout)

    # 5. Top 10 highest-scoring submissions
    wf_path = info_dir / "web_kernels_filtered_p0.json"
    kernels = json.loads(wf_path.read_text()).get("kernels", []) if wf_path.exists() else []
    top10 = kernels[:10]

    top_dir = REPO_ROOT / "top10_submissions"
    if top_dir.exists():
        shutil.rmtree(top_dir)
    top_dir.mkdir(parents=True, exist_ok=True)

    outputs_bundle_dir = WORK_RAW / "top10_outputs"
    datasets_bundle_dir = WORK_RAW / "attached_datasets"
    upstreams_code_dir = info_dir / "upstream_kernels_code"
    upstreams_out_dir = WORK_RAW / "upstream_kernels_outputs"

    seen_datasets: Set[str] = set()
    seen_upstreams: Set[str] = set()
    report: List[Dict[str, Any]] = []

    for rank, k in enumerate(top10, start=1):
        script_url = k.get("scriptUrl", "")
        ref = script_url[len("/code/") :].strip("/")
        ver_id = k.get("scriptVersionId")
        score = k.get("bestPublicScore")
        safe_name = f"{rank:02d}_" + re.sub(r"[^A-Za-z0-9._-]+", "_", ref.replace("/", "__"))

        k_repo_dir = top_dir / safe_name
        k_out_raw = outputs_bundle_dir / safe_name
        log(f"=== [Rank #{rank:02d}] {ref} | score={score} | ver={ver_id} ===")
        res_summary = dl.pull_kernel_complete(
            ref=ref,
            code_dir=k_repo_dir / "code",
            out_dir=k_out_raw,
            script_version_id=int(ver_id) if ver_id else None,
            download_outputs=True,
            max_output_file_mb=60,
        )

        # Copy logs & text metadata (< 512 KB) directly into top10_submissions/<rank>/logs_and_meta/
        meta_dir = k_repo_dir / "logs_and_meta"
        meta_dir.mkdir(parents=True, exist_ok=True)
        for out_f in sorted(k_out_raw.rglob("*")):
            if out_f.is_file() and out_f.suffix in {".log", ".txt", ".json", ".csv", ".md"} and out_f.stat().st_size <= 512 * 1024:
                rel = out_f.relative_to(k_out_raw)
                dest_f = meta_dir / rel
                dest_f.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(out_f, dest_f)

        attached_ds: List[str] = []
        attached_kernels: List[str] = []
        for ds in k.get("dataSources") or []:
            ds_url = ds.get("dataSourceUrl") or ""
            src_id = (ds.get("reference") or {}).get("sourceId")
            if ds_url.startswith("/datasets/"):
                d_ref = ds_url[len("/datasets/") :].strip("/")
                attached_ds.append(d_ref)
                if d_ref not in seen_datasets:
                    seen_datasets.add(d_ref)
                    dl.download_public_dataset_guarded(
                        d_ref,
                        datasets_bundle_dir / d_ref.replace("/", "__"),
                        max_zip_mb=90,
                    )
            elif ds_url.startswith("/code/"):
                k_up_ref = ds_url[len("/code/") :].strip("/")
                if k_up_ref != ref:
                    attached_kernels.append(k_up_ref)
                    if k_up_ref not in seen_upstreams:
                        seen_upstreams.add(k_up_ref)
                        want_out = k_up_ref in KEY_UPSTREAM_OUTPUT_KERNELS
                        safe_up = k_up_ref.replace("/", "__")
                        dl.pull_kernel_complete(
                            ref=k_up_ref,
                            code_dir=upstreams_code_dir / safe_up,
                            out_dir=upstreams_out_dir / safe_up,
                            script_version_id=int(src_id) if src_id else None,
                            download_outputs=want_out,
                            max_output_file_mb=40,
                        )

        res_summary["rank"] = rank
        res_summary["bestPublicScore"] = score
        res_summary["title"] = k.get("title")
        res_summary["attached_datasets"] = attached_ds
        res_summary["attached_kernels"] = attached_kernels
        (k_repo_dir / "submission_manifest.json").write_text(json.dumps(res_summary, indent=2))
        report.append(res_summary)

    # Also grab code+logs of Ranks 11..20 (tiny text, high insight value!)
    extra_code_dir = info_dir / "ranks_11_20_code"
    for rank, k in enumerate(kernels[10:20], start=11):
        script_url = k.get("scriptUrl", "")
        ref = script_url[len("/code/") :].strip("/")
        ver_id = k.get("scriptVersionId")
        safe_name = f"{rank:02d}_" + re.sub(r"[^A-Za-z0-9._-]+", "_", ref.replace("/", "__"))
        dl.pull_kernel_complete(
            ref=ref,
            code_dir=extra_code_dir / safe_name / "code",
            out_dir=extra_code_dir / safe_name / "logs",
            script_version_id=int(ver_id) if ver_id else None,
            download_outputs=False,
        )

    (info_dir / "top10_download_report.json").write_text(json.dumps(report, indent=2))
    (info_dir / "skipped_large_downloads.json").write_text(json.dumps(dl.skipped_large, indent=2))

    # Clean up bulky playwright_captured_api.json after saving competition_pages.json
    pw_cap = info_dir / "playwright_captured_api.json"
    if pw_cap.exists():
        try:
            cap = json.loads(pw_cap.read_text())
            pages_out = {}
            for plist in cap.get("competitions.PageService/ListPages", []):
                for p in plist.get("pages", []):
                    pages_out[p.get("name", "unknown")] = p.get("content", "")
            (info_dir / "competition_pages.json").write_text(json.dumps(pages_out, indent=2))
            pw_cap.unlink()
        except Exception:
            pass

    # Compress WORK_RAW subdirectories into archives/ keeping total repo size < 80 MB
    archives_dir = REPO_ROOT / "archives"
    if archives_dir.exists():
        shutil.rmtree(archives_dir)
    archives_dir.mkdir(parents=True, exist_ok=True)

    # Compress in priority order: top10_outputs, competition_data, starter_kit, attached_datasets, upstream_kernels_outputs
    priority_order = [
        "top10_outputs",
        "competition_data",
        "starter_kit",
        "attached_datasets",
        "upstream_kernels_outputs",
    ]
    accum_archive_bytes = 0
    MAX_ARCHIVE_BUDGET = 72 * 1024 * 1024  # 72 MB total compressed budget

    for name in priority_order:
        sub = WORK_RAW / name
        if not sub.exists() or not any(p.is_file() for p in sub.rglob("*")):
            continue
        tar_xz = archives_dir / f"{name}.tar.xz"
        log(f"Compressing {name} -> {tar_xz.name} ...")
        env = os.environ.copy()
        env["XZ_OPT"] = "-6 -T0"
        subprocess.run(["tar", "-cJf", str(tar_xz), name], cwd=str(WORK_RAW), env=env, check=True)
        sz = tar_xz.stat().st_size
        log(f"Archive {tar_xz.name}: {sz / (1024*1024):.2f} MB")
        if accum_archive_bytes + sz > MAX_ARCHIVE_BUDGET:
            log(f"Skipping git-commit of {tar_xz.name} ({sz/1e6:.1f} MB) to stay within 72 MB archive budget")
            tar_xz.unlink()
            continue
        accum_archive_bytes += sz
        if sz > 35 * 1024 * 1024:
            run_cmd(["split", "-b", "35m", "-d", str(tar_xz), str(tar_xz) + ".part"], check=True)
            tar_xz.unlink()

    shutil.rmtree(WORK_RAW, ignore_errors=True)
    log(f"Total compressed archives committed: {accum_archive_bytes / (1024*1024):.2f} MB")


def submit_to_kaggle(cmd_cfg: Dict[str, Any], has_auth: bool) -> None:
    if not has_auth:
        raise RuntimeError(
            "Cannot submit to Kaggle: no Kaggle credentials (KAGGLE_API_TOKEN or KAGGLE_USERNAME+KAGGLE_KEY) found in GitHub Secrets!"
        )
    sub_file = REPO_ROOT / cmd_cfg.get("submission_file", "submission.zip")
    message = cmd_cfg.get("message", "Verifiable quantum circuit compilation optimized submission")
    if not sub_file.exists():
        raise FileNotFoundError(f"Submission file not found: {sub_file}")

    log(f"Submitting {sub_file} ({sub_file.stat().st_size} bytes) with message: {message}")
    proc = run_cmd(
        ["kaggle", "competitions", "submit", "-c", COMP_SLUG, "-f", str(sub_file), "-m", message],
        timeout=300,
    )
    info_dir = REPO_ROOT / "kaggle_info"
    info_dir.mkdir(parents=True, exist_ok=True)
    submit_out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    (info_dir / "last_submit_cli_output.txt").write_text(submit_out)
    if proc.returncode != 0:
        raise RuntimeError(f"Kaggle submission failed: {submit_out}")

    log("Polling Kaggle submissions for public score...")
    latest_row: Dict[str, Any] = {}
    for attempt in range(120):
        time.sleep(30)
        s_proc = run_cmd(["kaggle", "competitions", "submissions", "-c", COMP_SLUG, "-v"])
        if s_proc.returncode == 0 and s_proc.stdout.strip():
            (info_dir / "my_submissions.csv").write_text(s_proc.stdout)
            lines = [ln for ln in s_proc.stdout.splitlines() if ln.strip() and not ln.startswith("Warning:")]
            if len(lines) >= 2:
                rows = list(csv.DictReader(lines))
                if rows:
                    latest_row = rows[0]
                    status = str(latest_row.get("status", "")).lower()
                    pub_score = latest_row.get("publicScore", "")
                    log(f"Poll #{attempt+1}: status={status}, publicScore={pub_score}")
                    if "complete" in status or "error" in status:
                        break

    (info_dir / "latest_submission_result.json").write_text(
        json.dumps(
            {
                "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "submission_file": str(sub_file.relative_to(REPO_ROOT)),
                "message": message,
                "latest_submission": latest_row,
            },
            indent=2,
        )
    )


def download_generators_and_refs(has_auth: bool) -> None:
    """Download starter kit, FeMoCo inputs, all milestone/public circuit generators, and lineage notebooks."""
    dl = KagglePublicDownloader(has_auth=has_auth)
    info_dir = REPO_ROOT / "kaggle_info"
    info_dir.mkdir(parents=True, exist_ok=True)
    if WORK_RAW.exists():
        shutil.rmtree(WORK_RAW)
    WORK_RAW.mkdir(parents=True, exist_ok=True)

    target_datasets = [
        "sohier/verifiable-circuit-compilation-starter-kit",
        "syed3000/vqcc-own-circuit-portfolio",
        "tonylica/quantum-ai-32-85306-task-generators",
        "rupam2020/qcc-no-bodies-milestone",
        "mliston/vqcc-milestone-generators-32-30740",
        "danishlynxthembones/vqcc-thembones-milestone-generators",
        "almondlabs/almond-labs-qcc-31-70105-demonstrable-advantage",
        "aaronflouro/vqcc-33-62172-bundle",
        "konradbhopenottaken/qcc-light-mu-selector-dqi",
        "ahmedberatozer/vqcc-v12-889q-verified-portfolio",
        "zongaobian/quantum-circuits-signed-digits-bmpsi-and-qrom",
        "iwanttorungemma9b/vqcc-dfthc-soft-word-loaders",
        "kozykappa/quantum-ai-dataset",
        "somejoint/qcc-ladder-parts",
        "somejoint/qcc-our-chemistry-b143-c60-xor2",
        "asteriospanoras/qcc-circuit-atlas",
    ]

    gen_ds_root = WORK_RAW / "generator_datasets"
    gen_ds_root.mkdir(parents=True, exist_ok=True)
    ds_manifests: Dict[str, Any] = {}
    seen_fcidump = False

    for ds_ref in target_datasets:
        safe = ds_ref.replace("/", "__")
        dest = gen_ds_root / safe
        dest.mkdir(parents=True, exist_ok=True)
        zip_tmp = WORK_RAW / f"_{safe}.zip"
        url = f"https://www.kaggle.com/api/v1/datasets/download/{ds_ref}"
        if dl.download_url_guarded(url, zip_tmp, max_mb=650, label=f"ds:{ds_ref}"):
            try:
                with zipfile.ZipFile(zip_tmp, "r") as z:
                    members_info = [{"name": zi.filename, "size": zi.file_size} for zi in z.infolist()]
                    ds_manifests[ds_ref] = members_info
                    (dest / "_zip_manifest.json").write_text(json.dumps(members_info, indent=2))
                    for zi in z.infolist():
                        if zi.is_dir():
                            continue
                        fn_low = zi.filename.lower()
                        # Keep source/scripts/docs (<15MB), one FeMoCo .fcidump (<150MB), small .npz (<4MB), small .kmb (<3MB)
                        if fn_low.endswith(".fcidump"):
                            keep = (not seen_fcidump) and (zi.file_size <= 150 * 1024 * 1024)
                            if keep:
                                seen_fcidump = True
                        else:
                            keep = (
                                (
                                    fn_low.endswith(
                                        (
                                            ".py",
                                            ".ipynb",
                                            ".cpp",
                                            ".c",
                                            ".h",
                                            ".hpp",
                                            ".rs",
                                            ".sh",
                                            ".md",
                                            ".txt",
                                            ".json",
                                            ".csv",
                                            ".toml",
                                            ".yaml",
                                            ".yml",
                                        )
                                    )
                                    and zi.file_size <= 15 * 1024 * 1024
                                )
                                or (fn_low.endswith((".npz", ".npy")) and zi.file_size <= 4 * 1024 * 1024)
                                or (fn_low.endswith((".kmb", ".kmx")) and zi.file_size <= 3 * 1024 * 1024)
                            )
                        # Also unpack nested .tar.gz / .tgz / .zip if small (<10 MB), e.g., code bundles (skip submission.zip)
                        if (
                            not keep
                            and fn_low.endswith((".tar.gz", ".tgz", ".zip"))
                            and "submission" not in fn_low
                            and zi.file_size <= 10 * 1024 * 1024
                        ):
                            keep = True
                        if keep:
                            z.extract(zi, dest)
                        elif fn_low.endswith(".kmb") and zi.file_size <= 1300 * 1024 * 1024:
                            # X-ray large .kmb (like dqi.kmb) in /tmp and save compact stats + flame chart!
                            try:
                                import hashlib as _hl
                                import kickmix as km

                                tmp_kmb = Path("/tmp/_inspect.kmb")
                                with z.open(zi) as src_f, open(tmp_kmb, "wb") as dst_f:
                                    h = _hl.sha256()
                                    while True:
                                        blk = src_f.read(4 * 1024 * 1024)
                                        if not blk:
                                            break
                                        h.update(blk)
                                        dst_f.write(blk)
                                c = km.Circuit.from_file(str(tmp_kmb), format="kmb")
                                st = c.operation_statistics()
                                stats_dict = {
                                    "filename": zi.filename,
                                    "file_size": zi.file_size,
                                    "sha256": h.hexdigest(),
                                    "num_qubits": int(c.num_qubits),
                                    "num_bits": int(getattr(c, "num_bits", 0)),
                                }
                                for attr in dir(st):
                                    if not attr.startswith("_"):
                                        val = getattr(st, attr)
                                        if isinstance(val, (int, float, str, bool)):
                                            stats_dict[attr] = val
                                safe_kmb = zi.filename.replace("/", "__")
                                (dest / f"_xray_{safe_kmb}.json").write_text(json.dumps(stats_dict, indent=2))
                                try:
                                    svg = c.flame_chart_svg()
                                    if len(svg) <= 2 * 1024 * 1024:
                                        (dest / f"_flame_{safe_kmb}.svg").write_text(svg)
                                except Exception:
                                    pass
                                tmp_kmb.unlink(missing_ok=True)
                            except Exception as k_exc:
                                log(f"X-ray skipped for {zi.filename}: {k_exc}")
                        elif fn_low.endswith(".zip") and zi.file_size <= 450 * 1024 * 1024:
                            try:
                                import hashlib as _hl
                                import kickmix as km

                                tmp_iz = Path("/tmp/_inner.zip")
                                with z.open(zi) as sf, open(tmp_iz, "wb") as df:
                                    shutil.copyfileobj(sf, df, length=4 * 1024 * 1024)
                                with zipfile.ZipFile(tmp_iz, "r") as iz:
                                    im = [{"name": ii.filename, "size": ii.file_size} for ii in iz.infolist()]
                                    (dest / f"_inner_{zi.filename.replace('/', '__')}.json").write_text(
                                        json.dumps(im, indent=2)
                                    )
                                    for ii in iz.infolist():
                                        if ii.filename.lower().endswith(".kmb") and ii.file_size > 3 * 1024 * 1024:
                                            tmp_kmb = Path("/tmp/_inspect_in.kmb")
                                            h = _hl.sha256()
                                            with iz.open(ii) as ksf, open(tmp_kmb, "wb") as kdf:
                                                while True:
                                                    blk = ksf.read(4 * 1024 * 1024)
                                                    if not blk:
                                                        break
                                                    h.update(blk)
                                                    kdf.write(blk)
                                            c = km.Circuit.from_file(str(tmp_kmb), format="kmb")
                                            st = c.operation_statistics()
                                            sd = {
                                                "filename": ii.filename,
                                                "sha256": h.hexdigest(),
                                                "num_qubits": int(c.num_qubits),
                                                "num_bits": int(getattr(c, "num_bits", 0)),
                                                "num_toffoli_like": int(st.num_toffoli_like),
                                            }
                                            (dest / f"_xray_in_{ii.filename.replace('/', '__')}.json").write_text(
                                                json.dumps(sd, indent=2)
                                            )
                                            tmp_kmb.unlink(missing_ok=True)
                                tmp_iz.unlink(missing_ok=True)
                            except Exception as iz_exc:
                                log(f"Inner zip inspect skipped for {zi.filename}: {iz_exc}")
            except Exception as exc:
                log(f"Warning extracting {ds_ref}: {exc}")
            finally:
                zip_tmp.unlink(missing_ok=True)

    (info_dir / "generator_datasets_manifests.json").write_text(json.dumps(ds_manifests, indent=2))

    # Also pull key lineage/generator notebooks
    lineage_kernels = [
        "aaronflouro/pushing-the-limits-bundle-apache-2-0",
        "b05204047elias/vqcc-33-40-sota-deferred-phase-repair",
        "almondlabs/almond-labs-qcc-31-69692-demonstrable-advantage",
        "almondlabs/almond-labs-qcc-31-69054-demonstrable-advantage",
        "varianceofx/vqcc-three-t-phase-compiler",
        "maoxin123/qcc-33-17-3-357-toffoli-chemistry-loaders",
        "jeffemerson/vqcc-milestone-thembones-cheaper-chem-loaders",
    ]
    # Search for any additional generator notebooks in the competition via ListKernels
    for search_term in ["generator", "milestone", "tonylica", "mliston", "reed-solomon", "chien", "invsqrt"]:
        sr = dl.post_web_api(
            "kernels.KernelsService/ListKernels",
            {
                "kernelFilterCriteria": {
                    "search": search_term,
                    "listRequest": {
                        "competitionId": COMP_ID,
                        "sortBy": "VOTE_COUNT",
                        "pageSize": 20,
                        "page": 1,
                    },
                },
                "detailFilterCriteria": {
                    "deletedAccessBehavior": "RETURN_NOTHING",
                    "unauthorizedAccessBehavior": "RETURN_NOTHING",
                },
            },
        )
        if isinstance(sr, dict):
            for k in sr.get("kernels") or []:
                su = k.get("scriptUrl", "")
                if su.startswith("/code/"):
                    kref = su[len("/code/") :].strip("/")
                    if kref not in lineage_kernels:
                        lineage_kernels.append(kref)

    lineage_dir = info_dir / "lineage_generators_code"
    for kref in lineage_kernels[:45]:
        safe_k = kref.replace("/", "__")
        if (REPO_ROOT / "kaggle_info" / "upstream_kernels_code" / safe_k).exists():
            continue
        dl.pull_kernel_complete(
            ref=kref,
            code_dir=lineage_dir / safe_k,
            out_dir=lineage_dir / safe_k / "logs",
            download_outputs=False,
        )

    # Pack generator_datasets into archives/generator_datasets.tar.xz
    archives_dir = REPO_ROOT / "archives"
    archives_dir.mkdir(parents=True, exist_ok=True)
    if any(p.is_file() for p in gen_ds_root.rglob("*")):
        tar_xz = archives_dir / "generator_datasets.tar.xz"
        env = os.environ.copy()
        env["XZ_OPT"] = "-6 -T0"
        subprocess.run(
            ["tar", "-cJf", str(tar_xz), "generator_datasets"],
            cwd=str(WORK_RAW),
            env=env,
            check=True,
        )
        sz = tar_xz.stat().st_size
        log(f"Created {tar_xz.name}: {sz / (1024*1024):.2f} MB")
        if sz > 35 * 1024 * 1024:
            run_cmd(["split", "-b", "35m", "-d", str(tar_xz), str(tar_xz) + ".part"], check=True)
            tar_xz.unlink()

    shutil.rmtree(WORK_RAW, ignore_errors=True)


def main() -> None:
    cmd_path = REPO_ROOT / "actions_cmd.json"
    if not cmd_path.exists():
        return
    cmd_cfg = json.loads(cmd_path.read_text())
    action = cmd_cfg.get("action", "noop")
    run_id = cmd_cfg.get("run_id", "0")
    log(f"Executing action={action!r} (run_id={run_id!r})")
    if action == "noop":
        return

    has_auth = setup_kaggle_auth()
    if action == "download_all":
        run_download_all(has_auth=has_auth)
    elif action == "download_generators":
        download_generators_and_refs(has_auth=has_auth)
    elif action == "submit":
        submit_to_kaggle(cmd_cfg, has_auth=has_auth)
    elif action == "check_subs":
        if has_auth:
            s_proc = run_cmd(["kaggle", "competitions", "submissions", "-c", COMP_SLUG, "-v"])
            if s_proc.stdout:
                (REPO_ROOT / "kaggle_info" / "my_submissions.csv").write_text(s_proc.stdout)
    else:
        raise ValueError(f"Unknown action: {action}")


if __name__ == "__main__":
    main()
