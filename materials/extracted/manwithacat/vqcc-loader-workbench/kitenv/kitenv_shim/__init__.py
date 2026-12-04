# Copyright 2026 James Barlow
# SPDX-License-Identifier: Apache-2.0
# AI-assisted (Claude, Anthropic), under the repository owner's direction.
"""kitenv shim (card C55): interpreter-level adaptations that let a contestant's Linux build kit run unchanged on macOS.

Imported from a .pth file in a per-run build venv, so it is active under `python -I`, under `env -i`, and in every
child interpreter the kit starts. Configuration sits next to this file (kitenv_config.json, written by kitrun.py),
because the environment may be wiped. Every adaptation that fires is appended to the run's adaptations.jsonl.

Adaptations:
  kickmix-redirect   `import kickmix` that would load a non-Mach-O file (e.g. the competition's Linux ELF kickmix.so,
                     copied anywhere by the kit) loads the accepted darwin build instead; the ELF file is untouched.
  sched-affinity     os.sched_getaffinity / os.sched_setaffinity (Linux-only) report all CPUs / do nothing.
"""
from __future__ import annotations

import importlib.abc
import importlib.machinery
import importlib.util
import json
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
try:
    with open(os.path.join(_HERE, "kitenv_config.json")) as _f:
        CFG = json.load(_f)
except OSError:
    CFG = {}

_MACHO = {b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe", b"\xca\xfe\xba\xbe", b"\xfe\xed\xfa\xcf", b"\xfe\xed\xfa\xce"}


def log(kind, **kw):
    path = CFG.get("log")
    if not path:
        return
    rec = dict(t=round(time.time(), 3), pid=os.getpid(), kind=kind, **kw)
    try:
        with open(path, "a") as f:
            f.write(json.dumps(rec) + "\n")
    except OSError:
        pass


def is_macho(path):
    try:
        with open(path, "rb") as f:
            return f.read(4) in _MACHO
    except OSError:
        return False


class KickmixRedirect(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path, target=None):
        if name != "kickmix" or not CFG.get("darwin_kickmix"):
            return None
        found = None
        for finder in sys.meta_path:
            if finder is self or not hasattr(finder, "find_spec"):
                continue
            try:
                found = finder.find_spec(name, path, target)
            except Exception:
                found = None
            if found is not None:
                break
        origin = getattr(found, "origin", None)
        target_so = CFG["darwin_kickmix"]
        if origin and os.path.realpath(origin) == os.path.realpath(target_so):
            return found
        kind = "kickmix-redirect" if not (origin and is_macho(origin)) else "kickmix-engine-pin"
        log(kind, would_load=origin, loaded=target_so)
        loader = importlib.machinery.ExtensionFileLoader("kickmix", target_so)
        return importlib.util.spec_from_file_location("kickmix", target_so, loader=loader)


if CFG.get("darwin_kickmix") and not any(isinstance(f, KickmixRedirect) for f in sys.meta_path):
    sys.meta_path.insert(0, KickmixRedirect())

if not hasattr(os, "sched_getaffinity"):
    def _getaff(pid):
        log("sched-affinity", call="getaffinity")
        return set(range(os.cpu_count() or 1))

    def _setaff(pid, cpus):
        log("sched-affinity", call="setaffinity", cpus=sorted(cpus)[:8])

    os.sched_getaffinity = _getaff
    os.sched_setaffinity = _setaff


# venv-inherit: a kit that makes its own venv from this interpreter (`python -m venv ...`) gets the same kitenv layers
# (.pth files and this shim), so its child venv sees the normalized numpy/scipy/kickmix/numba instead of falling back
# to Linux-only wheels.
def _patch_venv():
    try:
        import venv as _venv
    except Exception:
        return
    if getattr(_venv.EnvBuilder, "_kitenv_patched", False):
        return
    _orig = _venv.EnvBuilder.post_setup

    def post_setup(self, context):
        _orig(self, context)
        import glob
        import shutil
        try:
            here_sp = os.path.dirname(_HERE)
            child_sp = glob.glob(os.path.join(context.env_dir, "lib", "python3*", "site-packages"))[0]
            copied = []
            for pth in sorted(glob.glob(os.path.join(here_sp, "*kitenv*.pth"))):
                shutil.copy(pth, child_sp)
                copied.append(os.path.basename(pth))
            if not os.path.exists(os.path.join(child_sp, "kitenv_shim")):
                shutil.copytree(_HERE, os.path.join(child_sp, "kitenv_shim"))
            log("venv-inherit", venv=context.env_dir, pth=copied)
        except Exception as e:  # never break the kit's own venv creation
            log("venv-inherit-failed", venv=getattr(context, "env_dir", None), error=repr(e)[:200])

    _venv.EnvBuilder.post_setup = post_setup
    _venv.EnvBuilder._kitenv_patched = True


if CFG.get("venv_inherit", True):
    _patch_venv()
