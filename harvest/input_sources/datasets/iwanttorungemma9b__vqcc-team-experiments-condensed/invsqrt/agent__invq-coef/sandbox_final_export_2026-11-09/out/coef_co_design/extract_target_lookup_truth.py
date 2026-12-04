#!/usr/bin/env python3
"""Extract the 13b5bf7a lookup boundary as 256 exact row truth tables."""
from pathlib import Path
import hashlib
import json
from check_target_kmx_coeff_stage_maps import row_inputs, KMX, MODEL

M = (1 << 256) - 1
OUT = Path(__file__).resolve().parent / "target_lookup_truth_256.json"
STOP = 14363
OUTPUTS = [*range(14, 23), *range(24, 62)]


def main():
    xs = row_inputs()[0]
    q = [sum(((x >> bit) & 1) << row for row, x in enumerate(xs))
         for bit in range(22)] + [0] * 40
    entry_truth = None
    entry523_truth = None
    for line_no, line in enumerate(KMX.read_text().splitlines()[:STOP], 1):
        fields = line.split()
        if not fields:
            continue
        op = fields[0]
        ids = [int(token[1:]) for token in fields[1:]
               if token.startswith("q") and token[1:].isdigit()]
        if op in {"APPEND_TO_REGISTER", "REGISTER", "PUSH_CONDITION", "POP_CONDITION"} or op.startswith("BIT_"):
            continue
        if op == "X": q[ids[0]] ^= M
        elif op == "CX": q[ids[1]] ^= q[ids[0]]
        elif op == "CCX": q[ids[2]] ^= q[ids[0]] & q[ids[1]]
        elif op == "SWAP": q[ids[0]], q[ids[1]] = q[ids[1]], q[ids[0]]
        elif op == "CSWAP":
            control, left, right = ids
            delta = (q[left] ^ q[right]) & q[control]
            q[left] ^= delta; q[right] ^= delta
        elif op in {"R", "HMR"}:
            for wire in ids:
                q[wire] = 0
        elif op in {"Z", "CZ", "CCZ", "NEG", "Z_POW"}:
            pass
        else:
            raise ValueError((line_no, fields))
        if line_no == 261:
            entry_truth = q.copy()
        elif line_no == 523:
            entry523_truth = q.copy()
    assert entry_truth is not None and entry523_truth is not None
    data = json.loads(MODEL.read_text())
    row_data = data["rows"]
    table = {str(wire): hex(q[wire]) for wire in OUTPUTS}
    function_matches = {}
    for field in ["curvature", "derivative_base", "intercept_low", "intercept_high",
                  "initial_derivative_low10"]:
        width = max(int(row[field]).bit_length() for row in row_data)
        bits = [sum(((int(row[field]) >> bit) & 1) << a
                    for a, row in enumerate(row_data)) for bit in range(width)]
        matches = {}
        for bit, truth in enumerate(bits):
            if truth == 0 or truth == M:
                matches[str(bit)] = {"constant": int(truth == M)}
                continue
            wires = [wire for wire in OUTPUTS if q[wire] == truth or q[wire] == (truth ^ M)]
            if wires:
                matches[str(bit)] = {
                    "wires": wires,
                    "complemented": {str(wire): q[wire] != truth for wire in wires},
                }
        function_matches[field] = {
            "width": width,
            "matched_bits": len(matches),
            "missing_bits": sorted(set(range(width)) - {int(x) for x in matches}),
            "matches": matches,
        }
    result = {
        "evidence": "partial-check",
        "scope": "target KMX basis replay; all 256 row representatives with d=0 and HMR outcomes fixed to zero",
        "source": str(KMX),
        "source_sha256": hashlib.sha256(KMX.read_bytes()).hexdigest(),
        "text_lines": [261, STOP],
        "address_wires_at_entry": list(range(14, 22)),
        "output_wires": OUTPUTS,
        "entry_line_261_truth_all_wires_lsb_address": {str(wire): hex(value)
                                                       for wire, value in enumerate(entry_truth)},
        "entry_line_523_truth_all_wires_lsb_address": {str(wire): hex(value)
                                                       for wire, value in enumerate(entry523_truth)},
        "truth_hex_by_wire_lsb_address": table,
        "basis_truth_all_wires_lsb_address": {str(wire): hex(value)
                                             for wire, value in enumerate(q)},
        "coefficient_word_matches": function_matches,
    }
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({field: {k: v for k, v in item.items() if k != "matches"}
                      for field, item in function_matches.items()}, indent=2))


if __name__ == "__main__":
    main()
