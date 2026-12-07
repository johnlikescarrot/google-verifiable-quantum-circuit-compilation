"""Copy and summarize official competition verifier sources for offline analysis.

The competition verifiers define the exact cost/score formulas and acceptance
gates. This module copies the (small) verifier sources into ``probe/verifier_src``
and extracts the scoring-relevant code blocks into a JSON report so that local
optimization work can be grounded in the official implementation rather than in
reverse-engineered summaries.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCORE_PATTERNS = [
    r"score",
    r"cost",
    r"toffoli",
    r"T_T\b",
    r"T_CCX",
    r"lambda_eff",
    r"repetition",
    r"Q_total",
    r"T_total",
    r"REF",
]

DROP_DIRS = ("__pycache__",)


def _copy_tree(src: Path, dst: Path) -> list[str]:
    copied: list[str] = []
    if not src.is_dir():
        return copied
    for p in sorted(src.rglob("*")):
        if not p.is_file():
            continue
        if any(part in DROP_DIRS for part in p.parts):
            continue
        rel = p.relative_to(src)
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, target)
        copied.append(str(target))
    return copied


def _interesting_lines(text: str, window: int = 3) -> list[dict[str, Any]]:
    lines = text.splitlines()
    flags = [False] * len(lines)
    rx = re.compile("|".join(SCORE_PATTERNS), re.IGNORECASE)
    for i, line in enumerate(lines):
        if rx.search(line):
            for j in range(max(0, i - window), min(len(lines), i + window + 1)):
                flags[j] = True
    out: list[dict[str, Any]] = []
    block: list[str] = []
    start = 0
    for i, (line, flag) in enumerate(zip(lines, flags)):
        if flag:
            if not block:
                start = i
            block.append(line)
        elif block:
            out.append({"start_line": start + 1, "text": "\n".join(block)})
            block = []
    if block:
        out.append({"start_line": start + 1, "text": "\n".join(block)})
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--work-dir", default=".")
    p.add_argument("--out", default="probe/verifier_internals.json")
    p.add_argument("--src-out", default="probe/verifier_src")
    args = p.parse_args(argv)

    root = Path(args.work_dir).resolve()
    verifiers = root / "downloads" / "competition" / "verifiers"
    kickmix = root / "downloads" / "competition" / "kickmix"
    src_out = root / args.src_out
    src_out.mkdir(parents=True, exist_ok=True)

    copied: list[str] = []
    for sub in ("invsqrt", "dqi", "dfthcsos"):
        copied.extend(_copy_tree(verifiers / sub, src_out / sub))
    for extra in ("verifiable_circuit_compilation.pdf",):
        pdf = root / "downloads" / "competition" / extra
        if pdf.is_file():
            (src_out / "_has_pdf.txt").write_text(str(pdf.stat().st_size), encoding="utf-8")

    report: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "verifier_files": sorted(p.replace(str(root) + "/", "") for p in copied),
        "kickmix_present": (kickmix / "kickmix.so").is_file(),
        "snippets": {},
    }

    for path_str in copied:
        path = Path(path_str)
        if path.suffix != ".py" and path.suffix != ".md":
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        rel = str(path.relative_to(root))
        report["snippets"][rel] = _interesting_lines(text)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"copied {len(copied)} verifier files -> {src_out}")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
