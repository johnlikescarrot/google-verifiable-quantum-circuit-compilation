#!/usr/bin/env python3
"""
Download source code, metadata, and probe outputs/logs for the top 10
highest-scoring Kaggle notebooks in google-verifiable-quantum-circuit-compilation.
"""

import json
import os
import subprocess
from pathlib import Path

import requests

COMPETITION_SLUG = "google-verifiable-quantum-circuit-compilation"
OUT_DIR = Path("data/top10_kernels")

TOP_10_KERNELS = [
    {"rank": 1, "ref": "kozykappa/vqcc-33-62344-where-the-frontier-is-tight", "score": 33.62344},
    {"rank": 2, "ref": "dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction", "score": 33.62344},
    {"rank": 3, "ref": "areebbb/qai-trim-the-loader-tune-the-circuit-33-62344", "score": 33.62344},
    {"rank": 4, "ref": "alexchilton/33-62-lb-which-circuits-survive-private-salt", "score": 33.62344},
    {"rank": 5, "ref": "ozertuu/google-quantum-ai-vqcc-33-62344-sota-apex", "score": 33.62344},
    {"rank": 6, "ref": "mizeroluckygall/quantum-circuits-33-62344-one-norm-kink-refit", "score": 33.62344},
    {"rank": 7, "ref": "jinusun/vqcc-lb-33-62344-slack-step-kink-audit", "score": 33.62344},
    {"rank": 8, "ref": "goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62344", "score": 33.62344},
    {"rank": 9, "ref": "prvsiyan/verifier-guided-quantum-circuit-optimization", "score": 33.62343},
    {"rank": 10, "ref": "ghazarosbarseghyan91/vqcc-eda-errors-ablation-explainability-etc", "score": 33.62343},
]


def setup_credentials() -> dict:
    info = {
        "has_kaggle_username": bool(os.environ.get("KAGGLE_USERNAME")),
        "has_kaggle_key": bool(os.environ.get("KAGGLE_KEY")),
        "has_kaggle_api_token": bool(os.environ.get("KAGGLE_API_TOKEN")),
        "has_kaggle_json": bool(os.environ.get("KAGGLE_JSON")),
    }
    kaggle_dir = Path.home() / ".kaggle"
    kaggle_dir.mkdir(parents=True, exist_ok=True)
    if os.environ.get("KAGGLE_JSON"):
        p = kaggle_dir / "kaggle.json"
        p.write_text(os.environ["KAGGLE_JSON"])
        p.chmod(0o600)
    elif info["has_kaggle_username"] and info["has_kaggle_key"]:
        p = kaggle_dir / "kaggle.json"
        p.write_text(
            json.dumps(
                {
                    "username": os.environ["KAGGLE_USERNAME"],
                    "key": os.environ["KAGGLE_KEY"],
                }
            )
        )
        p.chmod(0o600)
    if info["has_kaggle_api_token"]:
        p = kaggle_dir / "access_token"
        p.write_text(os.environ["KAGGLE_API_TOKEN"].strip())
        p.chmod(0o600)
    return info


def run_cmd(cmd: list[str], timeout: int = 60) -> dict:
    try:
        res = subprocess.run(
            cmd,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return {
            "cmd": cmd,
            "returncode": res.returncode,
            "stdout": res.stdout[:4000],
            "stderr": res.stderr[:4000],
        }
    except subprocess.TimeoutExpired as e:
        return {
            "cmd": cmd,
            "returncode": -2,
            "timeout": timeout,
            "stdout": (e.stdout or "")[:2000],
            "stderr": (e.stderr or "")[:2000],
        }
    except Exception as e:
        return {"cmd": cmd, "returncode": -1, "error": str(e)}


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cred = setup_credentials()
    summary = {"credentials": cred, "kernels": [], "output_probe": {}, "comp_probe": {}}

    # 1. Pull all 10 kernels' source code + metadata
    for item in TOP_10_KERNELS:
        rank = item["rank"]
        ref = item["ref"]
        user, slug = ref.split("/", 1)
        kdir = OUT_DIR / f"{rank:02d}_{user}__{slug}"
        kdir.mkdir(parents=True, exist_ok=True)
        res = run_cmd(["kaggle", "kernels", "pull", ref, "-p", str(kdir), "-m"], timeout=60)
        entry = {
            "rank": rank,
            "ref": ref,
            "score": item["score"],
            "pull_rc": res["returncode"],
            "pull_stdout": res.get("stdout", ""),
            "pull_stderr": res.get("stderr", ""),
            "files": sorted(f.name for f in kdir.iterdir()) if kdir.exists() else [],
        }
        meta_path = kdir / "kernel-metadata.json"
        if meta_path.exists():
            meta = json.loads(meta_path.read_text())
            entry["metadata"] = meta
        summary["kernels"].append(entry)

    # 2. Test kaggle kernels output on rank 1 (to a temporary path outside git commit or inspect)
    tmp_out = Path("/tmp/kaggle_out_test")
    tmp_out.mkdir(parents=True, exist_ok=True)
    out_res = run_cmd(
        ["kaggle", "kernels", "output", TOP_10_KERNELS[0]["ref"], "-p", str(tmp_out)],
        timeout=120,
    )
    summary["output_probe"]["cli_output"] = out_res
    if tmp_out.exists():
        summary["output_probe"]["cli_files"] = [
            {"name": str(p.relative_to(tmp_out)), "size": p.stat().st_size}
            for p in tmp_out.rglob("*")
            if p.is_file()
        ]

    # 3. Test kagglehub.notebook_output_download on rank 1
    try:
        import kagglehub
        try:
            p = kagglehub.notebook_output_download(TOP_10_KERNELS[0]["ref"])
            p_path = Path(p)
            summary["output_probe"]["kagglehub_output"] = {
                "ok": True,
                "path": str(p_path),
                "files": [
                    {"name": str(f.relative_to(p_path)), "size": f.stat().st_size}
                    for f in p_path.rglob("*")
                    if f.is_file()
                ][:50],
            }
        except Exception as e:
            summary["output_probe"]["kagglehub_output"] = {"ok": False, "error": str(e)}

        try:
            cp = kagglehub.competition_download(COMPETITION_SLUG)
            summary["comp_probe"]["kagglehub_comp"] = {"ok": True, "path": str(cp)}
        except Exception as e:
            summary["comp_probe"]["kagglehub_comp"] = {"ok": False, "error": str(e)}
    except Exception as e:
        summary["output_probe"]["kagglehub_import_error"] = str(e)

    (OUT_DIR / "top10_manifest.json").write_text(json.dumps(summary, indent=2))
    print("Manifest written.")


if __name__ == "__main__":
    main()
