"""Merge disjoint local and Modal checkpoints for the exact k=13 scan."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).parent
manifest = json.loads((ROOT / "scalar42_k13_distributed_manifest.json").read_text())
total = math.comb(42, 13)
assert manifest["subset_size"] == 13 and manifest["total_subsets"] == total

files = [ROOT / name for name in manifest["prefix_files"]]
files += [ROOT / name for name in manifest.get("remote_segment_files", [])]
rows = []
for path in files:
    d = json.JSONDecoder().raw_decode(path.read_text().lstrip())[0]
    d["_file"] = str(path.relative_to(ROOT))
    rows.append(d)

witnesses = []
for row in rows:
    if row.get("result") == "WITNESS":
        witness = Path(row["_file"] + ".witness.json")
        if witness.exists():
            witnesses.append(str(witness.relative_to(ROOT)))

examined = sum(r["examined"] for r in rows)
dependent = sum(r["output_dependent"] for r in rows)
rankone = sum(r["rank_one_slice_tests"] for r in rows)
replacements = sum(r["local_replacements"] for r in rows)
hist = {str(i): sum(r["output_rank_histogram"].get(str(i), 0) for r in rows)
        for i in range(1, 14)}

intervals = []
for r in rows:
    if r["examined"]:
        intervals.append((r["start_ordinal"], r["next_ordinal"], r["_file"]))
intervals.sort()
overlap = any(a1 > b0 for (_, a1, _), (b0, _, _) in zip(intervals, intervals[1:]))
complete = (not overlap and intervals and intervals[0][0] == 0
            and intervals[-1][1] == total
            and all(left[1] == right[0] for left, right in zip(intervals, intervals[1:])))

state = "WITNESS" if witnesses else ("PASS" if complete and replacements == 0 else "RUNNING")
progress = {
    "result": state,
    "run_state": "DISTRIBUTED_LOCAL_AND_MODAL_ON_CD71_IDENTICAL_TENSOR",
    "subset_size": 13,
    "total_subsets": total,
    "examined": examined,
    "output_dependent": dependent,
    "rank_one_slice_tests": rankone,
    "local_replacements": replacements,
    "output_rank_histogram": hist,
    "partition_ranges": [{
        "part": r.get("part", "modal"), "start_ordinal": r["start_ordinal"],
        "end_ordinal": r["end_ordinal"], "examined": r["examined"],
        "next_ordinal": r["next_ordinal"], "file": r["_file"],
    } for r in rows],
    "worker_statuses": [r["result"] for r in rows],
    "worker_progress": rows,
    "witness_artifacts": witnesses,
    "cd71_tensor_block_sha256": manifest["tensor_sha256"],
    "scope": "Exact local rank-one replacement search across every 13-term subset of the 42-term S68 tensor.",
    "processed_intervals_disjoint": not overlap,
    "fully_covered": bool(complete),
}
(ROOT / "scalar42_local_tensor_first_k13_witness_progress.json").write_text(
    json.dumps(progress, indent=2) + "\n")
print(json.dumps({k: progress[k] for k in (
    "result", "examined", "total_subsets", "output_dependent",
    "rank_one_slice_tests", "local_replacements", "worker_statuses",
    "processed_intervals_disjoint", "fully_covered")}, indent=2))
