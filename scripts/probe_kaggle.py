#!/usr/bin/env python3
"""Probe Kaggle API reachability and credential state from a GitHub Actions runner.

Writes a markdown report to research/probe/REPORT.md. Never prints secret values.
"""
from __future__ import annotations

import json
import os
import sys
import traceback
from pathlib import Path

COMP = "google-verifiable-quantum-circuit-compilation"
OUT = Path("research/probe/REPORT.md")
lines: list[str] = []


def say(msg: str = "") -> None:
    lines.append(msg)
    print(msg)


def main() -> int:
    say("# Kaggle API probe")
    say()
    say(f"- python: {sys.version.split()[0]}")
    say(f"- KAGGLE_USERNAME present: {'YES' if os.environ.get('KAGGLE_USERNAME') else 'NO'}")
    say(f"- KAGGLE_KEY present: {'YES' if os.environ.get('KAGGLE_KEY') else 'NO'}")
    say(f"- KAGGLE_KEY len: {len(os.environ.get('KAGGLE_KEY', ''))}")
    say(f"- cwd: {os.getcwd()}")
    say()

    # What secrets are visible at all? We can only test by name.
    say("## Environment variables matching credential-ish names")
    say()
    say("```")
    for k in sorted(os.environ):
        up = k.upper()
        if any(t in up for t in ("KAGGLE", "TOKEN", "SECRET", "KEY", "PASS")):
            say(f"{k} = <set, {len(os.environ[k])} chars>")
    say("```")
    say()

    try:
        import kaggle  # noqa: F401
        from kaggle.api.kaggle_api_extended import KaggleApi
    except Exception:
        say("## kaggle package import FAILED")
        say("```")
        say(traceback.format_exc())
        say("```")
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text("\n".join(lines) + "\n")
        return 1

    api = KaggleApi()
    try:
        api.authenticate()
        say("## authenticate(): SUCCESS")
    except Exception:
        say("## authenticate(): FAILED")
        say("```")
        say(traceback.format_exc())
        say("```")
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text("\n".join(lines) + "\n")
        return 1
    say()

    # 1. Who am I
    say("## Competitions I have entered")
    say()
    say("```")
    try:
        entered = api.competitions_list(participant=True) or []
        for c in entered[:50]:
            say(f"{getattr(c, 'ref', '?')} | {getattr(c, 'title', '?')}")
    except Exception as exc:
        say(f"ERROR {type(exc).__name__}: {exc}")
    say("```")
    say()

    # 2. Kernel listing, score sorted
    say("## kernels_list(competition=..., sort_by=scoreDescending)")
    say()
    say("```")
    kernels = []
    try:
        kernels = api.kernels_list(competition=COMP, sort_by="scoreDescending", page_size=20)
        for k in kernels:
            say(
                f"rank-ish ref={k.ref} v{k.current_version_number} "
                f"score={getattr(k, 'score', None)} votes={getattr(k, 'total_votes', None)} "
                f"title={k.title!r}"
            )
    except Exception as exc:
        say(f"ERROR {type(exc).__name__}: {exc}")
    say("```")
    say()

    # 3. Sort by date, to see whether score sorting even works
    say("## kernels_list(sort_by=scoreAscending) sanity check")
    say()
    say("```")
    try:
        for k in api.kernels_list(competition=COMP, sort_by="scoreAscending", page_size=5):
            say(f"ref={k.ref} score={getattr(k, 'score', None)}")
    except Exception as exc:
        say(f"ERROR {type(exc).__name__}: {exc}")
    say("```")
    say()

    # 4. Try pulling the runner-up kernel source (no execution)
    if kernels:
        ref = kernels[0].ref
        say(f"## kernels_pull({ref}) -> source only")
        say()
        say("```")
        try:
            d = Path("research/probe/pulltest")
            d.mkdir(parents=True, exist_ok=True)
            api.kernels_pull(ref, str(d / "src"), metadata=True)
            for p in sorted(d.rglob("*")):
                if p.is_file():
                    say(f"{p} {p.stat().st_size}")
        except Exception as exc:
            say(f"ERROR {type(exc).__name__}: {exc}")
        say("```")
        say()

    # 5. Try kernels_output
    if kernels:
        ref = kernels[0].ref
        say(f"## kernels_output({ref})")
        say()
        say("```")
        try:
            d = Path("research/probe/outtest")
            d.mkdir(parents=True, exist_ok=True)
            api.kernels_output(ref, str(d), force=True)
            for p in sorted(d.rglob("*")):
                if p.is_file():
                    say(f"{p} {p.stat().st_size}")
        except Exception as exc:
            say(f"ERROR {type(exc).__name__}: {exc}")
        say("```")
        say()

    # 6. Competition files listing
    say("## competition files list")
    say()
    say("```")
    try:
        files = api.competition_list_files(COMP)
        for f in files:
            say(f"{getattr(f, 'name', f)} {getattr(f, 'totalBytes', '?')}")
    except Exception as exc:
        say(f"ERROR {type(exc).__name__}: {exc}")
    say("```")
    say()

    # 7. Leaderboard
    say("## leaderboard (top 20)")
    say()
    say("```")
    try:
        lb = api.competition_leaderboard_view(COMP)
        for i, row in enumerate(lb[:20], 1):
            say(f"{i}. {getattr(row, 'teamName', '?')} score={getattr(row, 'score', '?')}")
    except Exception as exc:
        say(f"ERROR {type(exc).__name__}: {exc}")
    say("```")
    say()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
