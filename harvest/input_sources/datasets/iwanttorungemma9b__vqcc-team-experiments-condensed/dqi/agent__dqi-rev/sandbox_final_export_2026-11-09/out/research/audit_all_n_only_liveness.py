"""Legacy scratch-target trace for reverse n_only_99 blocks.

This seeds every CCX target inside the multiplier, including scratch bits. It is
not an output-register liveness proof; use audit_actual_product_output_use.py
for claims about the syndrome target data.
"""
from __future__ import annotations

import json
import lzma
import re
from collections import Counter
from pathlib import Path

LOC = Path("/home/user/work/bundle/gf_locator/unextract.heads_located.jsonl")
STREAM = Path("/home/user/work/bundle/dqi_sections/unextract.kmx.xz")
Q_RE = re.compile(r"\bq(\d+)\b")

rows = [json.loads(line) for line in LOC.open()]
rows = [row for row in rows if row["T"] == 99 and len(row["work_qubits"]) == 24 and row["tgt"].startswith("S")]
by_start = {row["start"]: row for row in rows}
by_last = {row["end"] - 1: row for row in rows}
active: dict[int, dict] = {}
current = None
current_targets: set[int] = set()
current_internal_control = None
results = []
max_active = 0

def finish(row, reason, line_no=None, gate=None, tainted=None, targets=None):
    results.append({
        "target": row["tgt"],
        "head": row["head"],
        "start": row["start"],
        "end": row["end"],
        "result": reason,
        "first_event_line": line_no,
        "first_event_gate": gate,
        "tainted_controls": sorted(tainted or ()),
        "product_output_targets": sorted(targets or ()),
    })

with lzma.open(STREAM, "rt") as f:
    for line_no, line in enumerate(f, 1):
        parts = line.split()
        op = parts[0] if parts else ""
        qs = [int(x) for x in Q_RE.findall(line)]

        if line_no in by_start:
            current = by_start[line_no]
            current_targets = set()
            current_internal_control = None

        # Track all already-computed product outputs through the surrounding
        # circuit. A first nonlinear use proves that a standalone phase-only
        # replacement is not valid.
        done = []
        for key, state in active.items():
            taint = state["taint"]
            if op == "CCX" and len(qs) >= 3:
                controls, target = qs[:2], qs[2]
                used = sorted(set(controls) & taint)
                if used:
                    state["event"] = (line_no, line.rstrip(), used)
                    done.append(key)
                    continue
                if target in taint:
                    taint.add(target)
            elif op in ("CCZ", "CSWAP") and len(qs) >= 3:
                used = sorted(set(qs[:3]) & taint)
                if used:
                    state["event"] = (line_no, line.rstrip(), used)
                    done.append(key)
                    continue
            elif op == "SWAP" and len(qs) >= 2:
                a, b = qs[:2]
                aa, bb = a in taint, b in taint
                if aa != bb:
                    taint.discard(a)
                    taint.discard(b)
                    taint.add(b if aa else a)
            elif op == "CX" and len(qs) >= 2:
                control, target = qs[:2]
                if control in taint:
                    taint.add(target)
            elif op in ("HMR", "R") and qs:
                for q in qs:
                    taint.discard(q)
                if not taint:
                    state["event"] = (line_no, line.rstrip(), [])
                    done.append(key)

        for key in done:
            state = active.pop(key)
            event = state["event"]
            if event[2]:
                finish(state["row"], "nonlinear_control_before_HMR", event[0], event[1], event[2], state["outputs"])
            else:
                finish(state["row"], "HMR_before_nonlinear_control", event[0], event[1], (), state["outputs"])

        # While inside a product block, capture its actual CCX targets and
        # detect any use of an already-produced target bit inside the block.
        if current is not None:
            if op == "CCX" and len(qs) >= 3:
                controls, target = qs[:2], qs[2]
                used = sorted(set(controls) & current_targets)
                if used and current_internal_control is None:
                    current_internal_control = (line_no, line.rstrip(), used)
                current_targets.add(target)
            if line_no in by_last:
                row = current
                if current_internal_control is not None:
                    ev = current_internal_control
                    finish(row, "nonlinear_control_inside_product_block", ev[0], ev[1], ev[2], current_targets)
                elif not current_targets:
                    finish(row, "no_CCX_output_target_found", line_no, line.rstrip(), (), current_targets)
                else:
                    key = row["start"]
                    active[key] = {"row": row, "taint": set(current_targets), "outputs": set(current_targets)}
                    max_active = max(max_active, len(active))
                current = None

if current is not None:
    finish(current, "incomplete_product_block", targets=current_targets)
for state in active.values():
    finish(state["row"], "section_end_without_HMR_or_nonlinear_control", targets=state["outputs"])

results.sort(key=lambda item: item["start"])
counts = Counter(row["result"] for row in results)
summary = {"located_blocks": len(rows), "completed": len(results), "max_live_taint_states": max_active,
           "results": dict(counts)}
out = Path(__file__).with_name("n_only_liveness_all.json")
out.write_text(json.dumps({"summary": summary, "blocks": results}, indent=2) + "\n")
print(json.dumps(summary, indent=2))
for status, count in counts.items():
    print(status, count)
