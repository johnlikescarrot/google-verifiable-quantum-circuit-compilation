"""Small cell runner: execute every code cell of a notebook in order, in one namespace, and time each.

usage: python run_notebook_cells.py NOTEBOOK.ipynb --out DIR [--env KEY=VALUE ...]

Figures: matplotlib's Agg backend is forced and ``plt.show()`` is replaced by a save to
``DIR/<cell-id>[-n].png`` so plot cells run headless. Stdout of each cell is captured to
``DIR/<cell-id>.txt`` and echoed. A JSON summary (per-cell seconds, status, traceback) is
written to ``DIR/cell_timings.json``. Stops at the first failing cell unless ``--keep-going``.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import sys
import time
import traceback
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("notebook")
    ap.add_argument("--out", required=True)
    ap.add_argument("--env", action="append", default=[])
    ap.add_argument("--keep-going", action="store_true")
    args = ap.parse_args()
    for item in args.env:
        key, _, value = item.partition("=")
        os.environ[key] = value
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLBACKEND", "Agg")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    nb = json.loads(Path(args.notebook).read_text())
    ns: dict = {"__name__": "__main__"}
    summary = []
    counter = {"cell": "", "n": 0}

    def show(*_a, **_k):
        counter["n"] += 1
        suffix = "" if counter["n"] == 1 else f"-{counter['n']}"
        path = out / f"{counter['cell']}{suffix}.png"
        for num in plt.get_fignums():
            plt.figure(num).savefig(path, dpi=110, facecolor=plt.figure(num).get_facecolor())
        plt.close("all")
        print(f"[figure saved: {path}]")

    plt.show = show
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        cid = cell.get("id", f"cell{len(summary)}")
        counter["cell"], counter["n"] = cid, 0
        src = "".join(cell["source"])
        buf = io.StringIO()
        t0 = time.monotonic()
        status, tb = "ok", None
        try:
            with contextlib.redirect_stdout(buf):
                exec(compile(src, f"<cell {cid}>", "exec"), ns)
        except BaseException:  # noqa: BLE001 - record SystemExit too
            status, tb = "error", traceback.format_exc()
        seconds = time.monotonic() - t0
        text = buf.getvalue()
        (out / f"{cid}.txt").write_text(text + (tb or ""))
        print(f"=== cell {cid}: {status} in {seconds:.1f} s")
        print(text, end="")
        if tb:
            print(tb)
        summary.append({"cell": cid, "status": status, "seconds": round(seconds, 2), "traceback": tb})
        if status != "ok" and not args.keep_going:
            break
    (out / "cell_timings.json").write_text(json.dumps(summary, indent=2) + "\n")
    total = sum(s["seconds"] for s in summary)
    print(f"total {total:.1f} s over {len(summary)} code cells; {sum(s['status'] != 'ok' for s in summary)} failed")
    return 0 if all(s["status"] == "ok" for s in summary) else 1


if __name__ == "__main__":
    sys.exit(main())
