#!/usr/bin/env python3
"""
Download all outputs & logs for the top 10 Kaggle notebooks, inspect every
output archive/circuit (SHA-256, sizes, npz metadata), copy logs & small files
to data/top10_kernels/<dir>/output/ for PR sync, and probe kickmix + dataset sources.
"""

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZipFile

OUT_DIR = Path("data/top10_kernels")
MANIFEST_PATH = OUT_DIR / "top10_manifest.json"
MAX_COMMIT_FILE_BYTES = 2 * 1024 * 1024  # commit files <= 2MB (logs, jsons, etc.)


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


def run_cmd(cmd: list[str], timeout: int = 180) -> dict:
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
            "stdout": res.stdout[:6000],
            "stderr": res.stderr[:6000],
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


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def inspect_zip(zip_path: Path) -> dict:
    info = {"size": zip_path.stat().st_size, "sha256": sha256_bytes(zip_path.read_bytes()), "members": []}
    try:
        with ZipFile(zip_path, "r") as zf:
            for zi in zf.infolist():
                if zi.is_dir():
                    continue
                data = zf.read(zi.filename)
                member = {
                    "filename": zi.filename,
                    "file_size": zi.file_size,
                    "compress_size": zi.compress_size,
                    "crc": zi.CRC,
                    "sha256": hashlib.sha256(data).hexdigest(),
                }
                if zi.filename.endswith(".npz"):
                    try:
                        import io
                        import numpy as np
                        with np.load(io.BytesIO(data), allow_pickle=False) as npz:
                            npz_info = {}
                            for k in npz.files:
                                arr = npz[k]
                                npz_info[k] = {
                                    "shape": list(arr.shape),
                                    "dtype": str(arr.dtype),
                                }
                                if k == "W":
                                    npz_info[k]["l1_sum"] = float(np.sum(np.abs(arr)))
                                    npz_info[k]["min"] = float(np.min(arr))
                                    npz_info[k]["max"] = float(np.max(arr))
                            member["npz_summary"] = npz_info
                    except Exception as e:
                        member["npz_error"] = str(e)
                elif zi.filename.endswith((".kmb", ".kmx")):
                    member["header_hex"] = data[:32].hex()
                info["members"].append(member)
    except Exception as e:
        info["error"] = str(e)
    return info


def main():
    cred = setup_credentials()
    manifest = json.loads(MANIFEST_PATH.read_text())
    results = {
        "credentials": cred,
        "kickmix_probe": {},
        "kernels_outputs": [],
    }

    # Probe kickmix package availability
    try:
        import kickmix
        results["kickmix_probe"] = {
            "imported": True,
            "attrs": [a for a in dir(kickmix) if not a.startswith("_")][:60],
            "file": getattr(kickmix, "__file__", None),
        }
    except Exception as e:
        results["kickmix_probe"] = {"imported": False, "error": str(e)}

    tmp_root = Path(tempfile.mkdtemp(prefix="vqcc_out_"))
    try:
        for k in manifest["kernels"]:
            rank = k["rank"]
            ref = k["ref"]
            user, slug = ref.split("/", 1)
            kdir = OUT_DIR / f"{rank:02d}_{user}__{slug}"
            out_sub = kdir / "output"
            out_sub.mkdir(parents=True, exist_ok=True)

            dl_dir = tmp_root / f"{rank:02d}_{user}"
            dl_dir.mkdir(parents=True, exist_ok=True)
            res = run_cmd(["kaggle", "kernels", "output", ref, "-p", str(dl_dir)], timeout=300)

            k_report = {
                "rank": rank,
                "ref": ref,
                "score": k["score"],
                "output_rc": res["returncode"],
                "output_stdout": res.get("stdout", ""),
                "output_stderr": res.get("stderr", "")[-1500:],
                "files": [],
                "copied_small_files": [],
            }

            if dl_dir.exists():
                for f in sorted(dl_dir.rglob("*")):
                    if not f.is_file():
                        continue
                    rel = str(f.relative_to(dl_dir))
                    sz = f.stat().st_size
                    fentry = {"name": rel, "size": sz}
                    if f.suffix == ".zip":
                        fentry["zip_analysis"] = inspect_zip(f)
                    elif sz <= MAX_COMMIT_FILE_BYTES:
                        dest = out_sub / rel
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(f, dest)
                        fentry["sha256"] = sha256_bytes(f.read_bytes())
                        k_report["copied_small_files"].append(rel)
                    else:
                        fentry["sha256"] = sha256_bytes(f.read_bytes())
                    k_report["files"].append(fentry)

            # Clean dl_dir after inspecting to keep runner disk clean
            shutil.rmtree(dl_dir, ignore_errors=True)
            results["kernels_outputs"].append(k_report)
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)

    (OUT_DIR / "top10_outputs_inventory.json").write_text(json.dumps(results, indent=2))
    print("Completed top 10 output download & inspection.")


if __name__ == "__main__":
    main()
