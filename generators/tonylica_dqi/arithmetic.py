from __future__ import annotations

import json
from pathlib import Path
from typing import TextIO


BITS = range(104124, 104200)
ANCILLA = 65


def load_masks(path: Path) -> list[int]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [int(line.split("\t", 1)[1], 2) for line in lines[1:] if line]


def load_input_forms(path: Path) -> list[tuple[int, int]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    pairs = []
    for line in lines[1:]:
        if not line:
            continue
        _, left_bits, right_bits = line.split("\t")
        pairs.append((int(left_bits, 2), int(right_bits, 2)))
    return pairs


def qubits_for_mask(mask: int, wires: list[int]) -> list[int]:
    width = len(wires)
    return [wires[idx] for idx in range(width) if (mask >> (width - 1 - idx)) & 1]


def emit_parity_preparation(out: TextIO, mask: int, wires: list[int]) -> tuple[int, list[int]]:
    selected = qubits_for_mask(mask, wires)
    anchor = selected[0]
    Partners = selected[1:]
    for qubit in Partners:
        out.write(f"CX q{qubit} q{anchor}\n")
    return anchor, Partners


def emit_parity_restoration(out: TextIO, anchor: int, partners: list[int]) -> None:
    for qubit in reversed(partners):
        out.write(f"CX q{qubit} q{anchor}\n")


def emit_product_section(out: TextIO, wiring_path: Path) -> None:
    spec = json.loads(wiring_path.read_text(encoding="utf-8"))
    base = wiring_path.parent
    input_wires = [int(q) for q in spec["input_wires"]]
    output_wires = [int(q) for q in spec["output_wires"]]
    input_forms = load_input_forms(base / spec["input_forms"])
    output_masks = load_masks(base / spec["output_forms"])

    if len(input_forms) != len(output_masks):
        raise ValueError(f"Mismatched product table lengths in {wiring_path}")

    bit_iter = iter(BITS)
    for (left_mask, right_mask), out_mask in zip(input_forms, output_masks):
        meas_bit = next(bit_iter)
        left_anchor, left_partners = emit_parity_preparation(out, left_mask, input_wires)
        right_anchor, right_partners = emit_parity_preparation(out, right_mask, input_wires)
        out.write(f"CCX q{ANCILLA} q{left_anchor} q{right_anchor}\n")
        for target in qubits_for_mask(out_mask, output_wires):
            out.write(f"CX q{ANCILLA} q{target}\n")
        out.write(f"HMR q{ANCILLA} b{meas_bit}\n")
        out.write(f"CZ_IF q{left_anchor} q{right_anchor} b{meas_bit}\n")
        emit_parity_restoration(out, right_anchor, right_partners)
        emit_parity_restoration(out, left_anchor, left_partners)
