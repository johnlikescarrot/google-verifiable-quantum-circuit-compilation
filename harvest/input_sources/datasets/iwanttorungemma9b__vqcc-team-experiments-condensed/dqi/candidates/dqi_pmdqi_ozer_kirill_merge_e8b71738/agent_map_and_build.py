import collections
import gc
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import kickmix as km

ROOT = Path("/vol")
OUT = Path(__file__).resolve().parent / "out"
OUT.mkdir(parents=True, exist_ok=True)
BASE = ROOT / "inputs/pub_dqi.kmx"
TEAM = ROOT / "work/pm-dqi/yoyo_cache_probe/code/out/accepted_symmetric_merge.kmx"
OZER_KMB = ROOT / "inputs/pub/ozer_77bace9d.kmb"
KIRILL_KMB = ROOT / "inputs/pub/kirill_337cb049.kmb"
VERIFY = ROOT / "verifiers/dqi/verify_submission_dqi.py"

spec = importlib.util.spec_from_file_location("stream_diff", Path(__file__).with_name("stream_diff.py"))
sd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sd)
BIT_RE = re.compile(r"\bb(\d+)\b")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(8 << 20), b""):
            h.update(block)
    return h.hexdigest()


def convert(label, source):
    print("CONVERT_START", label, flush=True)
    c = km.Circuit.from_file(str(source), format="kmb")
    st = c.operation_statistics()
    target = OUT / f"{label}.kmx"
    c.to_file(str(target), format="kmx")
    info = {
        "kmb_sha256": sha(source),
        "kmx_sha256": sha(target),
        "Q": c.num_qubits,
        "static_T": int(st.num_toffoli_like),
        "operations": len(c),
        "kmx_bytes": target.stat().st_size,
    }
    del c
    gc.collect()
    print("CONVERT_DONE", label, json.dumps(info), flush=True)
    return target, info


def hunk_range(h):
    return int(h["a_line0"]), int(h["a_line0"]) + int(h["a_n"])


def overlap(x, y, pad=12):
    x0, x1 = hunk_range(x)
    y0, y1 = hunk_range(y)
    if x0 == x1 and y0 == y1:
        return x0 == y0
    return max(x0, y0) - pad < min(x1, y1) + pad


def complete(h):
    return "...TRUNCATED..." not in h["a_lines"] and "...TRUNCATED..." not in h["b_lines"]


def bit_ids(lines):
    result = set()
    for line in lines:
        result.update(int(m.group(1)) for m in BIT_RE.finditer(line))
    return result


def scan_bits(path):
    used = set()
    max_id = -1
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        for line in f:
            for m in BIT_RE.finditer(line):
                n = int(m.group(1))
                used.add(n)
                max_id = max(max_id, n)
    return used, max_id


def exact_lines_at(path, positions):
    wanted = set(positions)
    out = {}
    if not wanted:
        return out
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        for i, line in enumerate(f):
            if i in wanted:
                out[i] = line
            if i > max(wanted) and len(out) == len(wanted):
                break
    return out


def apply_patches(source, dest, patches):
    patches = sorted(patches, key=lambda p: (p["start"], p["remove"]))
    cursor = 0
    with open(source, encoding="utf-8", errors="replace", newline="") as f, open(
        dest, "w", encoding="utf-8", newline=""
    ) as g:
        for p in patches:
            start = p["start"]
            if start < cursor:
                raise ValueError(f"overlapping patches at {start} < {cursor}")
            while cursor < start:
                line = f.readline()
                if not line:
                    raise EOFError("input ended before patch")
                g.write(line)
                cursor += 1
            actual = []
            for _ in range(p["remove"]):
                line = f.readline()
                if not line:
                    raise EOFError("input ended inside patch")
                actual.append(line)
                cursor += 1
            if actual != p["expected"]:
                raise ValueError(f"exact patch source mismatch at {start}")
            g.writelines(p["replace"])
        while True:
            chunk = f.read(8 << 20)
            if not chunk:
                break
            g.write(chunk)


def hunk_t_delta(h):
    def t(d):
        return d.get("CCX", 0) + d.get("CCZ", 0)
    return t(h["b_counts"]) - t(h["a_counts"])


def main():
    start = time.monotonic()
    ozer_kmx, ozer_info = convert("ozer_77bace9d", OZER_KMB)
    kirill_kmx, kirill_info = convert("kirill_337cb049", KIRILL_KMB)
    expected_ozer = "77bace9de69cc6023fb58eda1c58dc70cb0966e5d420c09c2afb12e2fb536b92"
    expected_kirill = "337cb0497b4d115fde006f770682a6013c819cbd2f583c070d9e4185cf4eb06e"
    if ozer_info["kmb_sha256"] != expected_ozer:
        raise RuntimeError(f"Ozer input SHA mismatch: {ozer_info['kmb_sha256']}")
    if kirill_info["kmb_sha256"] != expected_kirill:
        raise RuntimeError(f"Kirill input SHA mismatch: {kirill_info['kmb_sha256']}")
    if sha(BASE) != "7bf6bbca57ca8eb39244262f0e322e953dc2b8d453e81e4370bf7117324345ac":
        raise RuntimeError("public base KMX SHA mismatch")
    if sha(TEAM) != "aedf6973574dac7c33e827073cf66e8cef40ffc12b13d55a5d6eb818fb18dbc7":
        raise RuntimeError("team-best KMX SHA mismatch")
    print("DIFF public base -> Ozer", flush=True)
    d_ozer = sd.align_diff(BASE, ozer_kmx)
    print("DIFF public base -> Kirill", flush=True)
    d_kirill = sd.align_diff(BASE, kirill_kmx)
    print("DIFF Ozer -> Kirill", flush=True)
    d_ozer_kirill = sd.align_diff(ozer_kmx, kirill_kmx)
    print("DIFF public base -> team best", flush=True)
    d_team = sd.align_diff(BASE, TEAM)
    for name, d in [("ozer", d_ozer), ("kirill", d_kirill), ("team", d_team), ("ozer_to_kirill", d_ozer_kirill)]:
        if any(not complete(h) for h in d["hunks"]):
            raise RuntimeError(f"truncated hunk in {name} diff; refusing to splice")
        print("DIFF_SUMMARY", name, json.dumps({"hunks": len(d["hunks"]), "equal_lines": d["equal_lines_outside_hunks"], "elapsed": d["elapsed_seconds"]}), flush=True)

    # Prove both public KMBs and the team-best KMX are exact reconstructions from the public base.
    reconstruction_checks = {}
    for name, target, diff in [("ozer", ozer_kmx, d_ozer), ("kirill", kirill_kmx, d_kirill), ("team", TEAM, d_team)]:
        rebuilt = OUT / f"{name}_reconstructed.kmx"
        patches = [{"start": h["a_line0"], "remove": h["a_n"], "expected": h["a_lines"], "replace": h["b_lines"]} for h in diff["hunks"]]
        apply_patches(BASE, rebuilt, patches)
        reconstruction_checks[name] = {"expected_sha256": sha(target), "reconstructed_sha256": sha(rebuilt), "exact": sha(target) == sha(rebuilt)}
        if not reconstruction_checks[name]["exact"]:
            raise RuntimeError(f"{name} reconstruction mismatch: {reconstruction_checks[name]}")
        if name != "team":
            rebuilt.unlink()

    # Select Kirill's complete public delta against pristine base only where the accepted team
    # stream preserves the exact 12-line anchor context and the source hunk itself is unchanged.
    # Hunk overlap is conservatively expanded by 12 lines on either side.
    selected = []
    conflicted = []
    for i, h in enumerate(d_kirill["hunks"]):
        hits = [j for j, t in enumerate(d_team["hunks"]) if overlap(h, t)]
        if hits:
            conflicted.append({"kirill_hunk": i, "team_hunks": hits, "base_range": list(hunk_range(h)), "T_delta": hunk_t_delta(h)})
        else:
            selected.append(i)

    # Group selected hunks that share a branch-new classical measurement name. If any member
    # of a group collides with a team edit, drop the entire group to avoid partial HMR repayment.
    kirill_bits, kirill_max_bit = scan_bits(kirill_kmx)
    base_bits, base_max_bit = scan_bits(BASE)
    team_bits, team_max_bit = scan_bits(TEAM)
    source_new_bits = kirill_bits - base_bits
    parents = list(range(len(d_kirill["hunks"])))

    def find(x):
        while parents[x] != x:
            parents[x] = parents[parents[x]]
            x = parents[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parents[rb] = ra

    bit_to_hunks = collections.defaultdict(list)
    for i, h in enumerate(d_kirill["hunks"]):
        touched = bit_ids(h["b_lines"]) & source_new_bits
        for bit in touched:
            bit_to_hunks[bit].append(i)
    for indices in bit_to_hunks.values():
        for j in indices[1:]:
            union(indices[0], j)
    conflicts_by_group = collections.defaultdict(list)
    for c in conflicted:
        conflicts_by_group[find(c["kirill_hunk"])].append(c)
    rejected_group_roots = set(conflicts_by_group)
    selected = [i for i in selected if find(i) not in rejected_group_roots]
    rejected_groups = [{"members": [i for i in range(len(parents)) if find(i) == r], "conflicts": cs}
                       for r, cs in conflicts_by_group.items()]

    # Check all selected source spans and their full 12-line contexts against the accepted stream.
    # The diff coordinates are in the public-base stream; shift them into TEAM before reading.
    # (Reading TEAM at raw base offsets incorrectly rejects every downstream hunk after the
    # earlier team insertions/deletions.)
    pads = []
    for i in selected:
        h = d_kirill["hunks"][i]
        pos = h["a_line0"]
        shift = sum(t["b_n"] - t["a_n"] for t in d_team["hunks"] if t["a_line0"] + t["a_n"] <= pos)
        mapped = pos + shift
        pads.extend(range(max(0, mapped - 12), mapped + h["a_n"] + 12))
    accepted_positions = {}
    if pads:
        accepted_positions = exact_lines_at(TEAM, pads)
    base_pads = []
    for i in selected:
        h = d_kirill["hunks"][i]
        pos = h["a_line0"]
        base_pads.extend(range(max(0, pos - 12), pos + h["a_n"] + 12))
    base_positions = exact_lines_at(BASE, base_pads)
    context_failures = []
    for i in selected:
        h = d_kirill["hunks"][i]
        pos = h["a_line0"]
        shift = sum(t["b_n"] - t["a_n"] for t in d_team["hunks"] if t["a_line0"] + t["a_n"] <= pos)
        mapped = pos + shift
        if any(base_positions.get(j) != accepted_positions.get(j + shift) for j in range(max(0, pos - 12), pos)):
            context_failures.append({"hunk": i, "side": "before", "base_pos": pos})
        if any(base_positions.get(j) != accepted_positions.get(j + shift) for j in range(pos + h["a_n"], pos + h["a_n"] + 12)):
            context_failures.append({"hunk": i, "side": "after", "base_pos": pos})
        actual = [accepted_positions.get(j) for j in range(mapped, mapped + h["a_n"])]
        if actual != h["a_lines"]:
            context_failures.append({"hunk": i, "side": "body", "base_pos": pos})
    if context_failures:
        bad_roots = {find(x["hunk"]) for x in context_failures}
        selected = [i for i in selected if find(i) not in bad_roots]

    # Shift public-base line coordinates into the accepted team stream.
    patches = []
    for i in selected:
        h = d_kirill["hunks"][i]
        pos = h["a_line0"]
        shift = sum(t["b_n"] - t["a_n"] for t in d_team["hunks"] if t["a_line0"] + t["a_n"] <= pos)
        mapped = pos + shift
        patches.append({"hunk": i, "start": mapped, "remove": h["a_n"], "expected": h["a_lines"], "replace": h["b_lines"]})

    # Remap only measurement names added by the public delta, allocating fresh names above all
    # names in the accepted stream. The map is stable across all imported hunks.
    selected_new_bits = set()
    for i in selected:
        selected_new_bits |= bit_ids(d_kirill["hunks"][i]["b_lines"]) & source_new_bits
    next_bit = max(team_max_bit, kirill_max_bit, base_max_bit) + 1
    bit_map = {}
    for old in sorted(selected_new_bits):
        while next_bit in team_bits or next_bit in kirill_bits or next_bit in base_bits:
            next_bit += 1
        bit_map[old] = next_bit
        next_bit += 1
    for p in patches:
        rewritten = p["replace"]
        for old, new_id in bit_map.items():
            rewritten = [re.sub(rf"\bb{old}\b", f"b{new_id}", line) for line in rewritten]
        p["replace"] = rewritten

    # Preserve exact, patchable source text in the report; emit candidate only when there is an
    # actual score-direction improvement at unchanged Q.
    team_circuit = km.Circuit.from_file(str(TEAM), format="kmx")
    team_static_t = int(team_circuit.operation_statistics().num_toffoli_like)
    del team_circuit
    gc.collect()
    candidate_kmx = OUT / "ozer_kirill_on_team_best.kmx"
    apply_patches(TEAM, candidate_kmx, patches)
    candidate = km.Circuit.from_file(str(candidate_kmx), format="kmx")
    candidate_stats = candidate.operation_statistics()
    candidate_info = {
        "Q": candidate.num_qubits,
        "static_T": int(candidate_stats.num_toffoli_like),
        "operations": len(candidate),
        "kmx_sha256": sha(candidate_kmx),
        "imported_kirill_hunks": selected,
        "imported_static_T_delta": sum(hunk_t_delta(d_kirill["hunks"][i]) for i in selected),
        "remapped_source_new_measurement_bits": bit_map,
    }
    expected_static = team_static_t + candidate_info["imported_static_T_delta"]
    if expected_static != candidate_info["static_T"]:
        raise RuntimeError(f"static-T check mismatch: expected {expected_static}, got {candidate_info['static_T']}")
    if candidate_info["Q"] < 892 or (candidate_info["Q"] == 892 and candidate_info["static_T"] < 395569):
        candidate_kmb = OUT / "ozer_kirill_on_team_best.kmb"
        candidate.to_file(str(candidate_kmb), format="kmb")
        candidate_info["kmb_sha256"] = sha(candidate_kmb)
        candidate_info["kmb_bytes"] = candidate_kmb.stat().st_size
        del candidate
        gc.collect()
        candidate_checks = {}
        for name, salt in [("reduced_default", None), ("reduced_kirill_merge", "pm-dqi-kirill-merge")]:
            jp = OUT / f"{name}.json"
            lp = OUT / f"{name}.log"
            cmd = [sys.executable, str(VERIFY), str(candidate_kmb), "--num-shots", "4096", "--batch-size", "256", "--log2-delta", "-32", "--max-workers", "2"]
            if salt:
                cmd += ["--salt", salt]
            with jp.open("w") as jf, lp.open("w") as lf:
                proc = subprocess.run(cmd, stdout=jf, stderr=lf)
            data = json.loads(jp.read_text())
            candidate_checks[name] = {"returncode": proc.returncode, "status": data.get("status"), "Q": data.get("num_qubits"), "static_T": data.get("max_toffoli_count"), "mean_T": data.get("toffoli_count"), "score": data.get("score"), "value_errors": data.get("value_errors"), "phase_errors": data.get("phase_errors")}
            print("CHECK", name, json.dumps(candidate_checks[name]), flush=True)
            if proc.returncode or data.get("status") != "PASS":
                break
        candidate_info["reduced_checks"] = candidate_checks
        candidate_info["reduced_status"] = "PASS" if len(candidate_checks) == 2 and all(v["status"] == "PASS" for v in candidate_checks.values()) else "FAIL"
        candidate_status = "candidate_emitted_and_reduced_checked"
    else:
        del candidate
        gc.collect()
        candidate_status = "no_candidate_emitted_no_score_improvement"

    summary = {
        "status": candidate_status,
        "base_kmx_sha256": sha(BASE),
        "team_kmx_sha256": sha(TEAM),
        "ozer": ozer_info,
        "kirill": kirill_info,
        "reconstruction_checks": reconstruction_checks,
        "diffs": {
            "base_to_ozer": {"hunks": len(d_ozer["hunks"]), "equal_lines": d_ozer["equal_lines_outside_hunks"]},
            "base_to_kirill": {"hunks": len(d_kirill["hunks"]), "equal_lines": d_kirill["equal_lines_outside_hunks"]},
            "ozer_to_kirill": {"hunks": len(d_ozer_kirill["hunks"]), "equal_lines": d_ozer_kirill["equal_lines_outside_hunks"], "hunk_counts": [h["a_counts"] | {"source_T_delta": hunk_t_delta(h)} for h in d_ozer_kirill["hunks"]]},
            "base_to_team": {"hunks": len(d_team["hunks"]), "equal_lines": d_team["equal_lines_outside_hunks"]},
        },
        "conflicted_kirill_hunks": conflicted,
        "rejected_measurement_components": rejected_groups,
        "context_failures": context_failures,
        "source_new_measurement_bits_count": len(source_new_bits),
        "imported_hunks": selected,
        "candidate": candidate_info,
        "runtime_seconds": time.monotonic() - start,
    }
    (OUT / "merge_report.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("SUMMARY", json.dumps({k: v for k, v in summary.items() if k not in ("conflicted_kirill_hunks", "rejected_measurement_components", "context_failures")}, indent=2), flush=True)


if __name__ == "__main__":
    main()
