#!/usr/bin/env python3
"""
GitHub Actions runner for Kaggle operations on:
  google-verifiable-quantum-circuit-compilation (competitionId=161954)

Supports actions in actions_cmd.json:
  - download_all: Download competition materials, official metric, paper source, starter kit,
                  and ALL 10 highest-scoring code submissions (notebooks, input datasets,
                  upstream input kernels, output files, execution logs).
  - submit:       Submit submission.zip to Kaggle and poll until scored.
  - check_subs:   Refresh competition submissions & leaderboard.
"""

import csv
import io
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
        print(proc.stdout[:3000])
    if proc.stderr:
        print(proc.stderr[:3000], file=sys.stderr)
    if check and proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(cmd)}")
    return proc


def setup_kaggle_auth() -> bool:
    """Discover and configure Kaggle credentials from any secret/variable convention safely."""
    kaggle_dir = Path.home() / ".kaggle"
    kaggle_dir.mkdir(parents=True, exist_ok=True)

    # Inspect secret & variable key names ONLY (never print values!)
    for map_env, label in [("ALL_SECRETS_JSON", "secrets"), ("ALL_VARS_JSON", "vars")]:
        raw_map = os.environ.get(map_env, "").strip()
        if raw_map.startswith("{"):
            try:
                parsed_map = json.loads(raw_map)
                safe_keys = sorted(k for k in parsed_map.keys() if k != "GITHUB_TOKEN")
                log(f"Available GitHub {label} keys: {safe_keys}")
                for k, v in parsed_map.items():
                    if k == "GITHUB_TOKEN" or not isinstance(v, str) or not v.strip():
                        continue
                    ku = k.upper()
                    vs = v.strip()
                    if vs.startswith("KGAT_") and not os.environ.get("KAGGLE_API_TOKEN"):
                        os.environ["KAGGLE_API_TOKEN"] = vs
                    elif vs.startswith("{") and ("username" in vs or "key" in vs):
                        os.environ.setdefault("KAGGLE_JSON", vs)
                    elif "KAGGLE" in ku and "USER" in ku:
                        os.environ.setdefault("KAGGLE_USERNAME", vs)
                    elif "KAGGLE" in ku and ("TOKEN" in ku or "PAT" in ku):
                        os.environ.setdefault("KAGGLE_API_TOKEN", vs)
                    elif "KAGGLE" in ku and ("KEY" in ku or "SECRET" in ku):
                        os.environ.setdefault("KAGGLE_KEY", vs)
            except Exception as exc:
                log(f"Warning inspecting {label} map: {exc}")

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
        log("Configured ~/.kaggle/kaggle.json")

    api_tok = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if api_tok:
        at = kaggle_dir / "access_token"
        at.write_text(api_tok)
        at.chmod(0o600)
        has_auth = True
        log("Configured ~/.kaggle/access_token")

    log(f"Kaggle credentials present: {has_auth}")
    if has_auth:
        run_cmd(["kaggle", "--version"])
    return has_auth


class KagglePublicDownloader:
    """Downloads public Kaggle kernels, outputs, logs, and datasets via REST v1 + gRPC-Web + kagglehub."""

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
        self._init_xsrf()

    def _init_xsrf(self) -> None:
        try:
            r = self.sess.get(CODE_URL, timeout=30)
            xsrf = self.sess.cookies.get("XSRF-TOKEN")
            if xsrf:
                self.xsrf_token = urllib.parse.unquote(xsrf)
                log("Obtained XSRF-TOKEN cookie")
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
            log(f"POST {endpoint} -> HTTP {r.status_code}: {r.text[:250]}")
        except Exception as exc:
            log(f"Error POST {endpoint}: {exc}")
        return None

    def get_v1(self, path: str, params: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        url = f"https://www.kaggle.com/api/v1/{path.lstrip('/')}"
        for s in ([self.auth_sess, self.sess] if self.has_auth else [self.sess]):
            try:
                r = s.get(url, params=params, timeout=60)
                if r.status_code == 200:
                    return r.json()
                log(f"GET v1/{path} -> HTTP {r.status_code}: {r.text[:200]}")
            except Exception as exc:
                log(f"Error GET v1/{path}: {exc}")
        return None

    def download_url_to_file(self, url: str, dest: Path) -> bool:
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            with self.sess.get(url, stream=True, timeout=180) as r:
                if r.status_code != 200:
                    log(f"Download {url[:80]} -> HTTP {r.status_code}")
                    return False
                with open(dest, "wb") as f:
                    for chunk in r.iter_content(chunk_size=1024 * 256):
                        if chunk:
                            f.write(chunk)
            return True
        except Exception as exc:
            log(f"Download error {url[:80]}: {exc}")
            return False

    def pull_kernel_complete(
        self,
        ref: str,
        code_dir: Path,
        out_dir: Path,
        script_version_id: Optional[int] = None,
        download_outputs: bool = True,
    ) -> Dict[str, Any]:
        """Download kernel source (.ipynb/.py), metadata, logs, and output files."""
        code_dir.mkdir(parents=True, exist_ok=True)
        out_dir.mkdir(parents=True, exist_ok=True)
        user_name, slug = ref.split("/", 1)
        got_code = False
        got_outputs = 0
        got_log = False

        # 1. Try Kaggle REST v1 kernels/pull
        pull_json = self.get_v1("kernels/pull", {"user_name": user_name, "kernel_slug": slug})
        if pull_json:
            (code_dir / "v1_pull_metadata.json").write_text(
                json.dumps({k: v for k, v in pull_json.items() if k != "blob"}, indent=2)
            )
            blob = pull_json.get("blob") or {}
            source = blob.get("source")
            lang = (blob.get("language") or "python").lower()
            ktype = (blob.get("kernelType") or "notebook").lower()
            ext = ".ipynb" if "notebook" in ktype else (".py" if "python" in lang else ".txt")
            if isinstance(source, str) and source:
                (code_dir / f"{slug}{ext}").write_text(source)
                got_code = True
            if not script_version_id and blob.get("scriptVersionId"):
                script_version_id = int(blob["scriptVersionId"])

        # 2. Try web API GetKernel / GetKernelBlob
        if not got_code or not script_version_id:
            gk = self.post_web_api(
                "kernels.KernelsService/GetKernel",
                {"userName": user_name, "kernelSlug": slug},
            )
            if gk:
                (code_dir / "web_get_kernel.json").write_text(json.dumps(gk, indent=2))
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

        # 3. Direct scriptcontent/{scriptVersionId}/download fallback
        if not got_code and script_version_id:
            dl_url = f"https://www.kaggle.com/kernels/scriptcontent/{script_version_id}/download"
            r = self.sess.get(dl_url, timeout=60)
            if r.status_code == 200 and r.content:
                txt_start = r.content[:64].lstrip()
                ext = ".ipynb" if txt_start.startswith(b"{") else ".py"
                (code_dir / f"{slug}{ext}").write_bytes(r.content)
                got_code = True
                log(f"Downloaded source via scriptcontent/{script_version_id}/download ({len(r.content)} bytes)")

        # 4. Authenticated CLI fallback if still needed
        if not got_code and self.has_auth:
            p = run_cmd(["kaggle", "kernels", "pull", ref, "-p", str(code_dir), "-m"])
            got_code = p.returncode == 0

        if not download_outputs:
            return {
                "ref": ref,
                "scriptVersionId": script_version_id,
                "got_code": got_code,
                "got_log": False,
                "output_files_count": 0,
            }

        # 5. Outputs & logs via REST v1 kernels/output
        out_json = self.get_v1("kernels/output", {"user_name": user_name, "kernel_slug": slug})
        if out_json:
            log_data = out_json.get("log")
            if log_data:
                if isinstance(log_data, str):
                    (out_dir / f"{slug}.log").write_text(log_data)
                else:
                    (out_dir / f"{slug}.log.json").write_text(json.dumps(log_data, indent=2))
                got_log = True
            files_list = out_json.get("files") or []
            for fitem in files_list:
                fname = fitem.get("fileName") or fitem.get("name")
                furl = fitem.get("url")
                if fname and furl:
                    target = out_dir / fname.lstrip("/")
                    if self.download_url_to_file(furl, target):
                        got_outputs += 1

        # 6. Web API ListKernelSessionOutput + ListKernelFiles fallback
        if script_version_id:
            if not got_log:
                so = self.post_web_api(
                    "kernels.KernelsService/ListKernelSessionOutput",
                    {"scriptVersionId": int(script_version_id), "pageSize": 100},
                )
                if so:
                    (out_dir / "web_session_output.json").write_text(json.dumps(so, indent=2))
                    if so.get("log"):
                        (out_dir / f"{slug}.log").write_text(
                            so["log"] if isinstance(so["log"], str) else json.dumps(so["log"], indent=2)
                        )
                        got_log = True

            if got_outputs == 0:
                kf = self.post_web_api(
                    "kernels.KernelsService/ListKernelFiles",
                    {"scriptVersionId": int(script_version_id), "pageSize": 100},
                )
                if kf:
                    (out_dir / "web_kernel_files.json").write_text(json.dumps(kf, indent=2))
                    for item in kf.get("files") or []:
                        fname = item.get("fileName") or item.get("name")
                        furl = item.get("url") or item.get("downloadUrl")
                        if not furl and fname:
                            act = self.post_web_api(
                                "kernels.KernelsService/GetKernelFileActionUrl",
                                {
                                    "scriptVersionId": int(script_version_id),
                                    "fileName": fname,
                                },
                            )
                            if act:
                                furl = act.get("url") or act.get("actionUrl")
                        if fname and furl:
                            if self.download_url_to_file(furl, out_dir / fname.lstrip("/")):
                                got_outputs += 1

        if got_outputs == 0 and self.has_auth:
            p = run_cmd(["kaggle", "kernels", "output", ref, "-p", str(out_dir)])
            if p.returncode == 0:
                got_outputs = sum(1 for x in out_dir.rglob("*") if x.is_file())

        log(
            f"Kernel {ref} (v={script_version_id}): got_code={got_code}, "
            f"got_log={got_log}, outputs={got_outputs}"
        )
        return {
            "ref": ref,
            "scriptVersionId": script_version_id,
            "got_code": got_code,
            "got_log": got_log,
            "output_files_count": got_outputs,
            "code_files": [str(p.relative_to(code_dir)) for p in sorted(code_dir.rglob("*")) if p.is_file()],
            "output_files": [str(p.relative_to(out_dir)) for p in sorted(out_dir.rglob("*")) if p.is_file()],
        }

    def download_public_dataset(self, ds_ref: str, dest_dir: Path) -> bool:
        dest_dir.mkdir(parents=True, exist_ok=True)
        # 1. Try kagglehub (works unauthenticated for public datasets)
        try:
            import kagglehub

            cache_path = Path(kagglehub.dataset_download(ds_ref))
            if cache_path.exists():
                for item in cache_path.rglob("*"):
                    if item.is_file():
                        rel = item.relative_to(cache_path)
                        out_p = dest_dir / rel
                        out_p.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(item, out_p)
                log(f"Downloaded dataset {ds_ref} via kagglehub ({sum(1 for _ in dest_dir.rglob('*') if _.is_file())} files)")
                return True
        except Exception as exc:
            log(f"kagglehub dataset_download({ds_ref}) fallback: {exc}")

        # 2. Try REST v1 datasets/download/<owner>/<slug>
        zip_tmp = dest_dir / "_dl.zip"
        v1_url = f"https://www.kaggle.com/api/v1/datasets/download/{ds_ref}"
        if self.download_url_to_file(v1_url, zip_tmp) and zip_tmp.stat().st_size > 100:
            try:
                with zipfile.ZipFile(zip_tmp, "r") as z:
                    z.extractall(dest_dir)
                zip_tmp.unlink(missing_ok=True)
                log(f"Downloaded dataset {ds_ref} via REST v1 zip")
                return True
            except Exception as exc:
                log(f"Unzip warning for {ds_ref}: {exc}")
        zip_tmp.unlink(missing_ok=True)

        # 3. Try CLI if authenticated
        if self.has_auth:
            p = run_cmd(["kaggle", "datasets", "download", "-d", ds_ref, "-p", str(dest_dir), "--unzip"])
            if p.returncode == 0:
                return True
        return False


def download_arxiv_paper(dl: KagglePublicDownloader, info_dir: Path) -> None:
    paper_dir = info_dir / "paper_2610_23832"
    paper_dir.mkdir(parents=True, exist_ok=True)
    eprint_tar = paper_dir / "eprint.tar.gz"
    if dl.download_url_to_file("https://arxiv.org/e-print/2610.23832", eprint_tar):
        try:
            with tarfile.open(eprint_tar, "r:*") as tf:
                tf.extractall(paper_dir)
            eprint_tar.unlink(missing_ok=True)
            log("Downloaded and extracted arXiv:2610.23832 LaTeX source!")
        except Exception as exc:
            log(f"Note extracting arXiv e-print (might be single tex/pdf): {exc}")


def search_public_vqcc_datasets(dl: KagglePublicDownloader, info_dir: Path) -> List[str]:
    found: List[str] = []
    for query in [
        "verifiable-circuit-compilation",
        "verifiable quantum circuit compilation",
        "dfthcsos",
        "vqcc verifiers",
    ]:
        res = dl.get_v1("datasets/list", {"search": query})
        if isinstance(res, list):
            for item in res:
                ref = item.get("ref")
                if ref and ref not in found:
                    found.append(ref)
    (info_dir / "discovered_public_datasets.json").write_text(json.dumps(found, indent=2))
    log(f"Discovered {len(found)} public VQCC-related datasets: {found[:15]}")
    return found


def run_download_all(has_auth: bool) -> None:
    dl = KagglePublicDownloader(has_auth=has_auth)
    info_dir = REPO_ROOT / "kaggle_info"
    info_dir.mkdir(parents=True, exist_ok=True)

    work_raw = REPO_ROOT / "work_tmp" / "raw_bundle"
    if work_raw.exists():
        shutil.rmtree(work_raw)
    work_raw.mkdir(parents=True, exist_ok=True)

    # 1. Official metric code (metric/google-quantum-ai-metric)
    log("=== Fetching official competition metric: metric/google-quantum-ai-metric ===")
    metric_dir = info_dir / "official_metric"
    dl.pull_kernel_complete(
        "metric/google-quantum-ai-metric",
        metric_dir / "code",
        metric_dir / "output",
        download_outputs=False,
    )

    # 2. Companion paper arXiv:2610.23832 LaTeX source
    log("=== Fetching arXiv:2610.23832 paper source ===")
    download_arxiv_paper(dl, info_dir)

    # 3. Search & download starter kit + public verifier/reference datasets
    discovered_ds = search_public_vqcc_datasets(dl, info_dir)
    starter_dir = work_raw / "starter_and_public_refs"
    priority_ds = ["sohier/verifiable-circuit-compilation-starter-kit"]
    for ds_ref in discovered_ds:
        low = ds_ref.lower()
        if any(w in low for w in ["starter", "verifier", "sample", "baseline", "reference"]):
            if ds_ref not in priority_ds:
                priority_ds.append(ds_ref)
    for ds_ref in priority_ds[:8]:
        dl.download_public_dataset(ds_ref, starter_dir / ds_ref.replace("/", "__"))

    # 4. If authenticated, also download official competition dataset & my_submissions
    if has_auth:
        comp_dl_dir = work_raw / "competition_data"
        comp_dl_dir.mkdir(parents=True, exist_ok=True)
        p = run_cmd(["kaggle", "competitions", "download", "-c", COMP_SLUG, "-p", str(comp_dl_dir)])
        if p.returncode == 0:
            for zf in list(comp_dl_dir.glob("*.zip")):
                with zipfile.ZipFile(zf, "r") as z:
                    z.extractall(comp_dl_dir)
                zf.unlink()
        subs_p = run_cmd(["kaggle", "competitions", "submissions", "-c", COMP_SLUG, "-v"])
        if subs_p.stdout:
            (info_dir / "my_submissions.csv").write_text(subs_p.stdout)

    # 5. Load exact filtered Top-10 list from web_kernels_filtered_p0.json (or fetch fresh)
    wf_path = info_dir / "web_kernels_filtered_p0.json"
    if wf_path.exists():
        kernels = json.loads(wf_path.read_text()).get("kernels", [])
    else:
        res = dl.post_web_api(
            "kernels.KernelsService/ListKernels",
            {
                "kernelFilterCriteria": {
                    "search": "",
                    "listRequest": {
                        "competitionId": COMP_ID,
                        "sortBy": "SCORE_DESCENDING",
                        "pageSize": 50,
                        "page": 1,
                        "excludeNonAccessedDatasources": True,
                    },
                },
                "detailFilterCriteria": {
                    "deletedAccessBehavior": "RETURN_NOTHING",
                    "unauthorizedAccessBehavior": "RETURN_NOTHING",
                },
            },
        )
        kernels = (res or {}).get("kernels", [])

    top10 = kernels[:10]
    top_dir = REPO_ROOT / "top10_submissions"
    if top_dir.exists():
        shutil.rmtree(top_dir)
    top_dir.mkdir(parents=True, exist_ok=True)

    outputs_bundle_dir = work_raw / "top10_outputs"
    datasets_bundle_dir = work_raw / "attached_datasets"
    upstreams_bundle_dir = work_raw / "upstream_kernels"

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
        )

        # Copy any text logs/small summaries (< 512 KB) directly into k_repo_dir/logs_and_meta for direct browsing
        meta_dir = k_repo_dir / "logs_and_meta"
        meta_dir.mkdir(parents=True, exist_ok=True)
        for out_f in sorted(k_out_raw.rglob("*")):
            if out_f.is_file() and (
                out_f.suffix in {".log", ".txt", ".json", ".csv", ".md"} and out_f.stat().st_size <= 512 * 1024
            ):
                rel = out_f.relative_to(k_out_raw)
                dest_f = meta_dir / rel
                dest_f.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(out_f, dest_f)

        # Process attached dataSources (datasets + upstream kernels)
        attached_ds: List[str] = []
        attached_kernels: List[Tuple[str, Optional[int]]] = []
        for ds in k.get("dataSources") or []:
            ds_url = ds.get("dataSourceUrl") or ""
            ref_info = ds.get("reference") or {}
            src_id = ref_info.get("sourceId")
            if ds_url.startswith("/datasets/"):
                d_ref = ds_url[len("/datasets/") :].strip("/")
                attached_ds.append(d_ref)
                if d_ref not in seen_datasets:
                    seen_datasets.add(d_ref)
                    dl.download_public_dataset(
                        d_ref,
                        datasets_bundle_dir / d_ref.replace("/", "__"),
                    )
            elif ds_url.startswith("/code/"):
                k_up_ref = ds_url[len("/code/") :].strip("/")
                if k_up_ref != ref:
                    attached_kernels.append((k_up_ref, int(src_id) if src_id else None))
                    if k_up_ref not in seen_upstreams:
                        seen_upstreams.add(k_up_ref)
                        up_dest = upstreams_bundle_dir / k_up_ref.replace("/", "__")
                        dl.pull_kernel_complete(
                            ref=k_up_ref,
                            code_dir=up_dest / "code",
                            out_dir=up_dest / "output",
                            script_version_id=int(src_id) if src_id else None,
                            download_outputs=True,
                        )

        res_summary["rank"] = rank
        res_summary["bestPublicScore"] = score
        res_summary["title"] = k.get("title")
        res_summary["attached_datasets"] = attached_ds
        res_summary["attached_kernels"] = [x[0] for x in attached_kernels]
        (k_repo_dir / "submission_manifest.json").write_text(json.dumps(res_summary, indent=2))
        report.append(res_summary)

    (info_dir / "top10_download_report.json").write_text(json.dumps(report, indent=2))

    # Also check Ranks 11..15 code + outputs into work_raw/extra_ranks_11_15 just in case they have complementary components!
    extra_dir = work_raw / "extra_ranks_11_15"
    for rank, k in enumerate(kernels[10:15], start=11):
        script_url = k.get("scriptUrl", "")
        ref = script_url[len("/code/") :].strip("/")
        ver_id = k.get("scriptVersionId")
        safe_name = f"{rank:02d}_" + re.sub(r"[^A-Za-z0-9._-]+", "_", ref.replace("/", "__"))
        dl.pull_kernel_complete(
            ref=ref,
            code_dir=extra_dir / safe_name / "code",
            out_dir=extra_dir / safe_name / "output",
            script_version_id=int(ver_id) if ver_id else None,
            download_outputs=True,
        )

    # Pack work_raw subdirectories into compact .tar.xz archives inside archives/ (<35MB per part)
    archives_dir = REPO_ROOT / "archives"
    if archives_dir.exists():
        shutil.rmtree(archives_dir)
    archives_dir.mkdir(parents=True, exist_ok=True)

    for sub in sorted(work_raw.iterdir()):
        if not sub.is_dir() or not any(sub.rglob("*")):
            continue
        tar_xz = archives_dir / f"{sub.name}.tar.xz"
        log(f"Compressing {sub.name} -> {tar_xz.name} ...")
        env = os.environ.copy()
        env["XZ_OPT"] = "-6 -T0"
        subprocess.run(
            ["tar", "-cJf", str(tar_xz), sub.name],
            cwd=str(work_raw),
            env=env,
            check=True,
        )
        sz_mb = tar_xz.stat().st_size / (1024 * 1024)
        log(f"Archive {tar_xz.name}: {sz_mb:.2f} MB")
        if tar_xz.stat().st_size > 35 * 1024 * 1024:
            run_cmd(["split", "-b", "35m", "-d", str(tar_xz), str(tar_xz) + ".part"], check=True)
            tar_xz.unlink()

    # Remove bulky playwright_captured_api.json if > 2MB (extract pages cleanly first)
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

    shutil.rmtree(REPO_ROOT / "work_tmp", ignore_errors=True)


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
        [
            "kaggle",
            "competitions",
            "submit",
            "-c",
            COMP_SLUG,
            "-f",
            str(sub_file),
            "-m",
            message,
        ],
        timeout=300,
    )
    info_dir = REPO_ROOT / "kaggle_info"
    info_dir.mkdir(parents=True, exist_ok=True)
    submit_out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    (info_dir / "last_submit_cli_output.txt").write_text(submit_out)
    if proc.returncode != 0:
        raise RuntimeError(f"Kaggle submission failed: {submit_out}")

    log("Polling Kaggle submissions for public score (up to ~55 minutes, scoring takes ~45m)...")
    latest_row: Dict[str, Any] = {}
    for attempt in range(120):
        time.sleep(30)
        s_proc = run_cmd(["kaggle", "competitions", "submissions", "-c", COMP_SLUG, "-v"])
        if s_proc.returncode == 0 and s_proc.stdout.strip():
            (info_dir / "my_submissions.csv").write_text(s_proc.stdout)
            lines = [
                ln
                for ln in s_proc.stdout.splitlines()
                if ln.strip() and not ln.startswith("Warning:")
            ]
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
