#!/usr/bin/env python3
"""Probe runner environment: egress reachability to Kaggle/GitHub/PyPI + credential presence.
Writes results to reports/probe.json so the sandbox can read them via git."""
import json, os, socket, subprocess, sys
from pathlib import Path

TARGETS = [
    ("kaggle_www", "https://www.kaggle.com/"),
    ("kaggle_api", "https://www.kaggle.com/api/v1/competitions/list"),
    ("kaggle_kernels", "https://www.kaggle.com/api/v1/kernels/list?pageSize=1"),
    ("github", "https://github.com/"),
    ("pypi", "https://pypi.org/simple/kaggle/"),
    ("raw_github", "https://raw.githubusercontent.com/quantumlib/Qualtran/main/README.md"),
    ("arxiv", "https://arxiv.org/abs/2610.23832"),
]

def probe(url):
    out = {"url": url}
    try:
        import urllib.request
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (probe)"})
        with urllib.request.urlopen(req, timeout=25) as r:
            body = r.read(2048)
            out.update(status=r.status, ok=True, bytes=len(body), head=body[:180].decode("utf-8", "replace"))
    except Exception as e:
        out.update(ok=False, error=f"{type(e).__name__}: {e}")
    return out

def main():
    rep = {
        "python": sys.version,
        "hostname": socket.gethostname(),
        "creds": {k: bool(os.environ.get(k)) for k in
                  ["KAGGLE_USERNAME", "KAGGLE_KEY", "KAGGLE_API_TOKEN", "KAGGLE_CONFIG_DIR",
                   "GH_TOKEN", "GITHUB_TOKEN"]},
        "kaggle_json_exists": Path("~/.kaggle/kaggle.json").expanduser().exists(),
        "probes": {},
        "dns": {},
    }
    for host in ["www.kaggle.com", "api.kaggle.com", "storage.googleapis.com", "pypi.org"]:
        try:
            rep["dns"][host] = socket.gethostbyname(host)
        except Exception as e:
            rep["dns"][host] = f"ERR {e}"
    for name, url in TARGETS:
        rep["probes"][name] = probe(url)
        print(name, rep["probes"][name].get("status"), flush=True)
    # try pip install kaggle
    r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "kaggle"], capture_output=True, text=True)
    rep["pip_kaggle"] = {"rc": r.returncode, "err": r.stderr[-500:]}
    Path("reports").mkdir(exist_ok=True)
    Path("reports/probe.json").write_text(json.dumps(rep, indent=2))
    print(json.dumps(rep["probes"], indent=1)[:2000])

if __name__ == "__main__":
    main()
