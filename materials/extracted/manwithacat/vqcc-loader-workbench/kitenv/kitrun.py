#!/usr/bin/env python3
# Copyright 2026 James Barlow
# SPDX-License-Identifier: Apache-2.0
# AI-assisted (Claude, Anthropic), under the repository owner's direction.
"""kitrun (card C55): run a contestant's build kit unchanged on macOS inside a normalized environment.

    python3 scripts/kitenv/kitrun.py RECIPE --kit KIT_ROOT --run NEW_RUN_DIR [--dry-run]
    python3 scripts/kitenv/kitrun.py --list

Per run (NEW_RUN_DIR must not exist):
  venv/            build interpreter: Homebrew CPython 3.13 + kickmix-venv site-packages (.pth) + kitenv_shim (.pth)
  official/        competition kickmix/ and verifiers/ from the official zip (hash-checked) + the darwin kickmix build
  sandbox.sb       sandbox-exec profile: no network; writes only to the run dir and system temp; no ~/.kaggle, ~/.ssh
  adaptations.jsonl  every shim adaptation that fired (one JSON line each)
  out/             the kit's output directory
  receipt.json     kit/launcher/engine hashes, command, exit code, seconds, adaptations summary, output hash vs expected
The kit is never edited. Pulled launchers run with `-I` (guard H7).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OFFICIAL_ZIP_SHA = "908ed2e587ca4ed5"   # sha256 prefix of the competition data zip (google-verifiable-quantum-circuit-compilation.zip)
# Set from the command line in main(): the interpreter whose site-packages (numpy, scipy, kickmix ...) the build venv
# inherits, the macOS kickmix engine, the competition data zip, and an optional extra site directory (e.g. numba).
PYTHON = Path(sys.executable)
DARWIN_KICKMIX: Path | None = None
OFFICIAL_ZIP: Path | None = None
EXTRAS: Path | None = None
GNU = {  # name in the kit's scripts -> Homebrew GNU tool
    "sha256sum": "/opt/homebrew/bin/gsha256sum", "realpath": "/opt/homebrew/bin/grealpath",
    "readlink": "/opt/homebrew/bin/greadlink", "sed": "/opt/homebrew/bin/gsed", "timeout": "/opt/homebrew/bin/gtimeout",
    "xargs": "/opt/homebrew/bin/gxargs", "grep": "/opt/homebrew/bin/ggrep", "date": "/opt/homebrew/bin/gdate",
    "stat": "/opt/homebrew/bin/gstat", "cp": "/opt/homebrew/bin/gcp", "nproc": "/opt/homebrew/bin/gnproc", "bash": "/opt/homebrew/bin/bash", "flock": "/opt/homebrew/bin/flock",
}
GNU_DIRS = ["/opt/homebrew/opt/coreutils/libexec/gnubin", "/opt/homebrew/opt/gnu-sed/libexec/gnubin",
            "/opt/homebrew/opt/grep/libexec/gnubin", "/opt/homebrew/opt/findutils/libexec/gnubin"]
INNER_PATH = "PATH=/usr/bin:/bin HOME=$H"
INNER_PATH_NEW = "PATH={gnubin}:/usr/bin:/bin HOME=$H"
MLISTON_PATH_REWRITE = "inner steps run under env -i PATH=/usr/bin:/bin; prepend kitenv gnubin (GNU tools, taskset)"

RECIPES = json.loads((HERE / "recipes.json").read_text())


def sha(p, n=None):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()[:n] if n else h.hexdigest()


def tree_sha(root):
    h = hashlib.sha256()
    for p in sorted(Path(root).rglob("*")):
        if p.is_file() and not p.is_symlink():
            h.update(str(p.relative_to(root)).encode() + b"\0" + sha(p).encode() + b"\n")
    return h.hexdigest()


def make_venv(run, extras=False):
    info = json.loads(subprocess.run([str(PYTHON), "-c", "import sys,sysconfig,json;print(json.dumps("
                                      "[sys._base_executable, sysconfig.get_paths()['purelib']]))"],
                                     capture_output=True, text=True, check=True).stdout)
    base, parent_site = info
    venv = run / "venv"
    subprocess.run([base, "-m", "venv", str(venv)], check=True)
    sp = Path(subprocess.run([str(venv / "bin/python"), "-c", "import site;print(site.getsitepackages()[0])"],
                             capture_output=True, text=True, check=True).stdout.strip())
    (sp / "kitenv_parent_site.pth").write_text(parent_site + "\n")
    if extras:
        if EXTRAS is None:
            raise SystemExit("this recipe needs --extras DIR (a site directory with numba/llvmlite for the build venv)")
        (sp / "kitenv_extras.pth").write_text(str(EXTRAS) + "\n")
    shutil.copytree(HERE / "kitenv_shim", sp / "kitenv_shim")
    (sp / "kitenv_shim/kitenv_config.json").write_text(json.dumps(
        dict(darwin_kickmix=str(DARWIN_KICKMIX), log=str(run / "adaptations.jsonl")), indent=1))
    (sp / "zz_kitenv_shim.pth").write_text("import kitenv_shim\n")
    return venv / "bin/python"


def make_official(run):
    if OFFICIAL_ZIP is None or not OFFICIAL_ZIP.is_file():
        raise SystemExit("pass --competition-zip PATH (google-verifiable-quantum-circuit-compilation.zip)")
    assert sha(OFFICIAL_ZIP).startswith(OFFICIAL_ZIP_SHA), "official zip hash"
    off = run / "official"
    with zipfile.ZipFile(OFFICIAL_ZIP) as z:
        for n in z.namelist():
            if n.startswith(("kickmix/", "verifiers/")) and not n.endswith("/"):
                assert ".." not in n.split("/")
                (off / n).parent.mkdir(parents=True, exist_ok=True)
                (off / n).write_bytes(z.read(n))
    shutil.copy(DARWIN_KICKMIX, off / "kickmix" / DARWIN_KICKMIX.name)
    return off


def make_gnubin(run):
    g = run / "gnubin"
    g.mkdir()
    for name, tool in GNU.items():
        if Path(tool).exists():
            (g / name).symlink_to(tool)
    # the full GNU sets under their plain names (BSD wc pads counts, BSD sed -i needs a suffix, BSD grep -Z decompresses)
    for d in GNU_DIRS:
        for t in sorted(Path(d).glob("*")) if Path(d).is_dir() else []:
            if not (g / t.name).exists() and t.name != "taskset":
                (g / t.name).symlink_to(t)
    log = run / "adaptations.jsonl"
    (g / "taskset").write_text(
        "#!/bin/sh\n# kitenv (C55): macOS has no taskset; drop the CPU list and run the command\n"
        f"printf '{{\"kind\": \"taskset-dropped\", \"args\": \"%s\"}}\\n' \"$2\" >> '{log}'\n"
        'if [ "$1" = "-c" ]; then shift 2; fi\nexec "$@"\n')
    (g / "taskset").chmod(0o755)
    return g


def copy_kit(kit, run, rewrites, fmt):
    dst = run / "kit"
    shutil.copytree(kit, dst, symlinks=True)
    done = []
    for rel, old, new, why in rewrites:
        f = dst / rel
        txt = f.read_text()
        new = new.format(**fmt)
        n = txt.count(old)
        assert n >= 1, f"rewrite anchor not found in {rel}: {old!r}"
        before = hashlib.sha256(txt.encode()).hexdigest()
        txt = txt.replace(old, new)
        f.write_text(txt)
        done.append(dict(file=rel, count=n, old=old, new=new, reason=why, sha256_before=before,
                         sha256_after=hashlib.sha256(txt.encode()).hexdigest()))
    return dst, done


def rezip(dst, specs):
    """Kaggle unpacks *.zip inside datasets. Re-pack an unpacked tree to the zip path the kit expects (sorted members,
    fixed timestamps). The container bytes cannot match the original; content is bound by the kit's member checks."""
    done = []
    for zrel, trel, members_json in specs:
        z, t = dst / zrel, dst / trel
        assert not z.exists() and t.is_dir(), (zrel, trel)
        names = sorted(json.loads((dst / members_json[0]).read_text())[members_json[1]]) if members_json else \
            sorted(str(q.relative_to(t)) for q in t.rglob("*") if q.is_file())
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
            for n in names:
                zi = zipfile.ZipInfo(n, date_time=(1980, 1, 1, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o100644 << 16
                zf.writestr(zi, (t / n).read_bytes())
        done.append(dict(zip=zrel, tree=trel, members=len(names), member_list_from=members_json, rezip_sha256=sha(z)))
    return done


def regzip(dst, specs):
    """Kaggle also decompresses *.gz inside datasets. For every X.gz the kit references (regex over a JSON file) whose
    plain X survived, write X.gz (gzip level 9, mtime 0, no name). Generated .gz files (no plain X) are left alone."""
    import gzip
    import re
    done = []
    for tree_rel, refs_rel in specs:
        tree = dst / tree_rel
        refs = sorted(set(re.findall(r'[\w/.-]+\.gz', (dst / refs_rel).read_text())))
        for ref in refs:
            gz, plain = tree / ref, tree / ref[:-3]
            if gz.exists() or not plain.exists():
                continue
            with open(plain, "rb") as fi, open(gz, "wb") as fo:
                with gzip.GzipFile(filename="", mode="wb", fileobj=fo, compresslevel=9, mtime=0) as g:
                    g.write(fi.read())
            done.append(dict(gz=ref, plain_sha256=sha(plain), regzip_sha256=sha(gz)))
    return done


def make_sandbox(run):
    home = Path.home()
    prof = f"""(version 1)
(allow default)
(deny network*)
(deny file-read* (subpath "{home}/.kaggle") (subpath "{home}/.ssh"))
(deny file-write*)
(allow file-write* (subpath "{run}") (subpath "/private/tmp") (subpath "/private/var/folders")
       (subpath "/dev/fd") (literal "/dev/null") (literal "/dev/stdout") (literal "/dev/stderr") (literal "/dev/tty") (literal "/dev/dtracehelper"))
"""
    (run / "sandbox.sb").write_text(prof)
    return run / "sandbox.sb"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("recipe", nargs="?")
    ap.add_argument("--kit", type=Path)
    ap.add_argument("--run", type=Path)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--engine", type=Path, help="macOS kickmix extension to load (default: the kickmix of --python)")
    ap.add_argument("--python", type=Path, default=Path(sys.executable),
                    help="Python 3.13 with numpy/scipy/kickmix whose site-packages the build venv inherits")
    ap.add_argument("--competition-zip", type=Path, default=Path(os.environ.get("KITENV_COMPETITION_ZIP", "")),
                    help="the competition data zip (or env KITENV_COMPETITION_ZIP)")
    ap.add_argument("--extras", type=Path, help="extra site directory for recipes with extras (e.g. numba 0.68.1)")
    a = ap.parse_args()
    global DARWIN_KICKMIX, PYTHON, OFFICIAL_ZIP, EXTRAS
    PYTHON = a.python
    OFFICIAL_ZIP = a.competition_zip.resolve() if str(a.competition_zip) else None
    EXTRAS = a.extras.resolve() if a.extras else None
    if a.engine:
        DARWIN_KICKMIX = a.engine.resolve()
    elif a.recipe:
        DARWIN_KICKMIX = Path(subprocess.run([str(PYTHON), "-c", "import kickmix;print(kickmix.__file__)"],
                                             capture_output=True, text=True, check=True).stdout.strip())
    if a.list or not a.recipe:
        for k, r in RECIPES.items():
            print(f"{k:14} {r['about']}")
        return
    r = RECIPES[a.recipe]
    kit, run = a.kit.resolve(), a.run.resolve()
    run.mkdir(parents=True, exist_ok=False)
    py = make_venv(run, extras=r.get("extras", False))
    off = make_official(run)
    sb = make_sandbox(run)
    gnubin = make_gnubin(run)
    out = run / "out"
    for d in r.get("mkdirs", []):
        Path(d.format(run=str(run))).mkdir(parents=True, exist_ok=True)
    fmt = dict(py=str(py), kit=str(kit), official=str(off), out=str(out), run=str(run), gnubin=str(gnubin))
    rewrites_done, rec_rezip = [], []
    if r.get("copy_kit"):
        kit_used, rewrites_done = copy_kit(kit, run, r.get("rewrites", []), fmt)
        fmt["kit"] = str(kit_used)
        rec_rezip = rezip(kit_used, r.get("rezip", [])) + regzip(kit_used, r.get("regzip", []))
    argv = ["/usr/bin/sandbox-exec", "-f", str(sb)] + [x.format(**fmt) for x in r["argv"]]
    rec = dict(card="C55", recipe=a.recipe, about=r["about"], kit=str(kit), kit_tree_sha256=tree_sha(kit),
               darwin_kickmix_sha256=sha(DARWIN_KICKMIX), official_kickmix_so_sha256=sha(off / "kickmix/kickmix.so"),
               argv=argv, expect=r["expect"], driver_rewrites=rewrites_done, rezipped=rec_rezip,
               gnubin={n: t for n, t in GNU.items() if Path(t).exists()} | {"taskset": "kitenv pass-through",
                                                                        "gnu_dirs": GNU_DIRS})
    env = dict(PATH=f"{gnubin}:/opt/homebrew/bin:/usr/bin:/bin", HOME=str(Path.home()), LANG="C.UTF-8")
    env.update({k: v.format(**fmt) for k, v in r.get("env", {}).items()})
    rec["recipe_env"] = {k: v.format(**fmt) for k, v in r.get("env", {}).items()}
    if r.get("not_isolated"):
        rec["not_isolated"] = r["not_isolated"]
    if a.dry_run:
        print(json.dumps(rec, indent=1))
        return
    t0 = time.time()
    with open(run / "run.stdout", "x") as so, open(run / "run.stderr", "x") as se:
        try:
            rc = subprocess.run(argv, stdout=so, stderr=se, stdin=subprocess.DEVNULL, cwd=run, env=env,
                                timeout=r["timeout"]).returncode
        except subprocess.TimeoutExpired:
            rc = "timeout"
    rec.update(exit_code=rc, seconds=round(time.time() - t0, 1))
    outp = Path(r["output"].format(**fmt))
    if outp.exists():
        rec.update(output=str(outp), output_sha256=sha(outp), output_bytes=outp.stat().st_size)
        rec["match"] = rec["output_sha256"].startswith(r["expect"])
    if r.get("compare_sha256sums"):
        sums, prefix, outprefix = (x.format(**fmt) for x in r["compare_sha256sums"])
        res = {}
        for line in open(sums):
            h, name = line.split()
            if name.startswith(prefix):
                f = Path(outprefix + name[len(prefix):])
                res[name] = f.exists() and sha(f) == h
        rec["compared"] = res
        rec["match"] = bool(rec.get("match")) and bool(res) and all(res.values())
    if r.get("success"):
        logs = (run / "run.stdout").read_text(errors="replace") + (run / "run.stderr").read_text(errors="replace")
        rec["success_line"] = r["success"] in logs
        rec["match"] = bool(rec.get("match")) and rec["success_line"]
    ev = [json.loads(l) for l in open(run / "adaptations.jsonl")] if (run / "adaptations.jsonl").exists() else []
    rec["adaptations"] = dict(collections.Counter(e["kind"] for e in ev))
    rec["adaptation_examples"] = {k: next(e for e in ev if e["kind"] == k) for k in rec["adaptations"]}
    (run / "receipt.json").write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps({k: rec[k] for k in ("recipe", "exit_code", "seconds", "adaptations", "success_line", "compared") if k in rec}
                     | {k: rec.get(k) for k in ("output_sha256", "match")}))
    sys.exit(0 if rec.get("match") else 1)


if __name__ == "__main__":
    main()
