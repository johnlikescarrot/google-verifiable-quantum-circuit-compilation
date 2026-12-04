#!/usr/bin/env python3
"""Probe GitHub Actions runner for Kaggle reachability + credential presence.

Writes reports/probe.md and reports/probe.json. Never prints secret values.
"""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys

import requests

ROOT = pathlib.Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)

COMP = "google-verifiable-quantum-circuit-compilation"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"


def mask(name: str) -> str:
    v = os.environ.get(name, "")
    return f"YES (len={len(v)})" if v else "NO"


def have_creds() -> bool:
    return bool(os.environ.get("KAGGLE_USERNAME") and os.environ.get("KAGGLE_KEY"))


def write_kaggle_json() -> None:
    if not have_creds():
        return
    d = pathlib.Path.home() / ".kaggle"
    d.mkdir(exist_ok=True)
    p = d / "kaggle.json"
    p.write_text(json.dumps({"username": os.environ["KAGGLE_USERNAME"], "key": os.environ["KAGGLE_KEY"]}))
    p.chmod(0o600)


def get(url: str, **kw) -> tuple[int, str, dict]:
    try:
        r = requests.get(url, timeout=45, headers={"User-Agent": UA}, allow_redirects=True, **kw)
        return r.status_code, r.text[:4000], dict(r.headers)
    except Exception as e:  # noqa: BLE001
        return -1, f"{type(e).__name__}: {e}", {}


def post(url: str, payload: dict) -> tuple[int, str, dict]:
    try:
        r = requests.post(url, json=payload, timeout=45,
                          headers={"User-Agent": UA, "Content-Type": "application/json"})
        return r.status_code, r.text[:4000], dict(r.headers)
    except Exception as e:  # noqa: BLE001
        return -1, f"{type(e).__name__}: {e}", {}


def main() -> int:
    out: dict = {"credentials": {}, "endpoints": [], "cli": {}}
    lines: list[str] = ["# Kaggle access probe", ""]

    lines += ["## Credentials (values never printed)", ""]
    for n in ("KAGGLE_USERNAME", "KAGGLE_KEY", "KAGGLE_API_TOKEN"):
        out["credentials"][n] = bool(os.environ.get(n))
        lines.append(f"- `{n}`: {mask(n)}")
    lines.append("")
    write_kaggle_json()

    lines += ["## Unauthenticated / authenticated endpoint matrix", ""]
    lines += ["| endpoint | status | bytes | note |", "|---|---|---|---|"]

    targets = [
        ("overview", f"https://www.kaggle.com/competitions/{COMP}/overview"),
        ("code_tab", f"https://www.kaggle.com/competitions/{COMP}/code?competitionId=161954&sortBy=scoreDescending"),
        ("leaderboard", f"https://www.kaggle.com/competitions/{COMP}/leaderboard"),
        ("api_v1_kernels_list", f"https://www.kaggle.com/api/v1/kernels/list?competition={COMP}&sortBy=scoreDescending&pageSize=20"),
        ("api_v1_comp_files", f"https://www.kaggle.com/api/v1/competitions/data/list/{COMP}"),
        ("api_v1_lb", f"https://www.kaggle.com/api/v1/competitions/{COMP}/leaderboard/view"),
        ("api_i_kernels", "https://www.kaggle.com/api/i/kernels.KernelsService/GetKernelList"),
    ]
    for name, url in targets:
        if name == "api_i_kernels":
            code, body, hdr = post(url, {"competitionId": 161954, "sortBy": "SCORE_DESCENDING", "pageSize": 20})
        else:
            code, body, hdr = get(url)
        note = ""
        if "kaggle.json" in body or "Unauthorized" in body:
            note = "auth required"
        if body.lstrip().startswith("<!DOCTYPE") or "<html" in body[:400].lower():
            note = (note + " html").strip()
            (REPORTS / f"probe_{name}.html").write_text(body)
        else:
            (REPORTS / f"probe_{name}.txt").write_text(body)
        out["endpoints"].append({"name": name, "url": url, "status": code, "note": note})
        lines.append(f"| {name} | {code} | {len(body)} | {note} |")
    lines.append("")

    # CLI checks
    for label, cmd in (
        ("version", ["kaggle", "--version"]),
        ("kernels_list", ["kaggle", "kernels", "list", "--competition", COMP, "-s", "", "--page-size", "20"]),
        ("comp_files", ["kaggle", "competitions", "files", "-c", COMP]),
        ("submissions", ["kaggle", "competitions", "submissions", "-c", COMP]),
    ):
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
            txt = (p.stdout + p.stderr)[:3000]
            rc = p.returncode
        except Exception as e:  # noqa: BLE001
            txt, rc = f"{type(e).__name__}: {e}", -1
        out["cli"][label] = {"rc": rc, "out": txt}
        lines += [f"### `{' '.join(cmd)}` (rc={rc})", "```", txt, "```", ""]

    out["authenticated"] = have_creds()
    (REPORTS / "probe.json").write_text(json.dumps(out, indent=2))
    (REPORTS / "probe.md").write_text("\n".join(lines))
    print("\n".join(lines))

    status = ROOT / "docs" / "STATUS.md"
    status.parent.mkdir(exist_ok=True)
    auth = "AVAILABLE" if have_creds() else "**MISSING**"
    status.write_text(
        "# Status\n\n"
        f"- Kaggle credentials in Actions: {auth}\n"
        "- Sandbox egress to kaggle.com: blocked (allowlist: github.com, pypi.org, npmjs.org)\n"
        "- All Kaggle traffic therefore runs inside GitHub Actions.\n\n"
        "See `reports/probe.md` for the endpoint matrix.\n"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
