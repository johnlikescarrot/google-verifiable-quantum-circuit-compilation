from __future__ import annotations

import json
from pathlib import Path
from typing import TextIO


ROOT = Path(__file__).resolve().parent / "selector"
GAUGE_OPS = json.loads((ROOT / "gauge_ops.json").read_text(encoding="utf-8"))
PHASE_CONTROL_QUBITS = json.loads((ROOT / "phase_control_qubits.json").read_text(encoding="utf-8"))

COUNT = 64
WIDTH = 12
STAGE_BASE = 278481
SWAP_TEMP = 278480
SELECT_BASE = 319953
LAMBDA_BITS = [320721 + bit for bit in range(WIDTH)]
MU_BITS = [320733 + bit for bit in range(WIDTH)]
MU_NOT_BITS = [320745 + bit for bit in range(WIDTH)]
MU_MATCH_BITS = [320757 + bit for bit in range(WIDTH)]
MU_ALL_BITS = [320769 + step for step in range(11)]
ROOT_1330_GATED_BITS = [320780 + idx for idx in range(COUNT)]


def load_residual_maps() -> list[tuple[int, list[int]]]:
    rows = []
    with (ROOT / "residual_maps.tsv").open("r", encoding="utf-8") as fh:
        next(fh)
        for line in fh:
            fields = line.rstrip("\n").split("\t")
            rows.append((int(fields[0]), [int(mask, 2) for mask in fields[1:]]))
    return rows


def load_comparators() -> list[list[tuple[int, int]]]:
    layers: dict[int, list[tuple[int, int]]] = {}
    with (ROOT / "odd_even_comparators.tsv").open("r", encoding="utf-8") as fh:
        next(fh)
        for line in fh:
            layer_s, left_s, right_s = line.rstrip("\n").split("\t")
            layers.setdefault(int(layer_s), []).append((int(left_s), int(right_s)))
    return [layers[idx] for idx in sorted(layers)]


def gauges(out: TextIO) -> None:
    for kind, first, second in GAUGE_OPS:
        if kind == "Z":
            out.write(f"Z_IF q{first} b{second}\n")
        else:
            out.write(f"CX_IF q{first} q{second}\n")


def emit_lambda_phase(out: TextIO) -> None:
    for idx, bit in enumerate(ROOT_1330_GATED_BITS):
        out.write(f"BIT_STORE1 b{bit}\n")
        for bit_pos in range(6):
            if (idx >> bit_pos) & 1:
                out.write(f"BIT_STORE0_IF b{bit} b{LAMBDA_BITS[bit_pos]}\n")
            else:
                out.write(f"BIT_INVERT b{LAMBDA_BITS[bit_pos]}\n")
                out.write(f"BIT_STORE0_IF b{bit} b{LAMBDA_BITS[bit_pos]}\n")
                out.write(f"BIT_INVERT b{LAMBDA_BITS[bit_pos]}\n")
        for qubit in PHASE_CONTROL_QUBITS[idx]:
            out.write(f"Z_IF q{qubit} b{bit}\n")
        out.write(f"BIT_STORE0 b{bit}\n")
