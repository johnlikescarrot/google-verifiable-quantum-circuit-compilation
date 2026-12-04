#!/usr/bin/env python3
"""
Test authenticated/unauthenticated access to Kaggle CLI (with six), kagglehub,
and direct Kaggle kernel scriptcontent/output URLs from GitHub Actions.
"""

import json
import os
import subprocess
from pathlib import Path

import requests

COMPETITION_SLUG = "google-verifiable-quantum-circuit-compilation"
OUT_DIR = Path("data/top10_kernels")

TEST_KERNELS = [
    ("kozykappa/vqcc-33-62344-where-the-frontier-is-tight", 378064838),
    ("ozertuu/google-quantum-ai-vqcc-33-62344-sota-apex", 377907652),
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


def run_cmd(cmd: list[str], timeout: int = 120) -> dict:
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return {
            "cmd": cmd,
            "returncode": res.returncode,
            "stdout": res.stdout[:6000],
            "stderr": res.stderr[:6000],
        }
    except Exception as e:
        return {"cmd": cmd, "returncode": -1, "error": str(e)}


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    report = {"credentials": setup_credentials()}

    # 1. Test kaggle CLI with six installed
    report["kaggle_version"] = run_cmd(["kaggle", "--version"])
    report["kaggle_kernels_list"] = run_cmd(
        [
            "kaggle",
            "kernels",
            "list",
            "--competition",
            COMPETITION_SLUG,
            "--sort-by",
            "scoreDescending",
            "--page-size",
            "10",
        ]
    )
    report["kaggle_kernels_pull"] = run_cmd(
        [
            "kaggle",
            "kernels",
            "pull",
            TEST_KERNELS[0][0],
            "-p",
            str(OUT_DIR / "test_pull"),
            "-m",
        ]
    )
    report["kaggle_comp_files"] = run_cmd(
        ["kaggle", "competitions", "files", "-c", COMPETITION_SLUG]
    )

    # 2. Test direct scriptcontent URL
    for slug, vid in TEST_KERNELS[:1]:
        url = f"https://www.kaggle.com/kernels/scriptcontent/{vid}/download"
        try:
            r = requests.get(
                url,
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=30,
                allow_redirects=True,
            )
            report["direct_scriptcontent"] = {
                "url": url,
                "status_code": r.status_code,
                "content_type": r.headers.get("content-type"),
                "len": len(r.content),
                "preview": r.text[:1500],
            }
        except Exception as e:
            report["direct_scriptcontent"] = {"url": url, "error": str(e)}

    # 3. Test kagglehub public dataset / competition download without auth
    try:
        import kagglehub

        report["kagglehub_version"] = getattr(kagglehub, "__version__", "unknown")
        try:
            p = kagglehub.dataset_download("manwithacat/vqcc-apache-public-circuits")
            report["kagglehub_public_dataset"] = {"ok": True, "path": p}
        except Exception as e:
            report["kagglehub_public_dataset"] = {"ok": False, "error": str(e)}
    except Exception as e:
        report["kagglehub_import_error"] = str(e)

    (OUT_DIR / "probe_report_v2.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2)[:4000])


if __name__ == "__main__":
    main()
