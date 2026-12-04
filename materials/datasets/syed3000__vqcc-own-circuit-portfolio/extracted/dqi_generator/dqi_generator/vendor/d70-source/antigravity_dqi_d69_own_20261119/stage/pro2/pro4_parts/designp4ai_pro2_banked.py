# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Bind the two Linux-verified Pro 2 emitters across the original emission recorders."""
from collections import Counter
from contextlib import contextmanager
import hashlib
import inspect
from pathlib import Path

D67 = "design67_converter_phase63_unscaled_a2_upgrade"
D68 = "design68_seam_wth_q889_upgrade"
PINS = {
    D67: "1f30434b686e0f61e03a4100c18164dc3626349d92591eba712a310f8bd947c4",
    D68: "6d4b4e48e5a9e6378e17714accb3df7f89c9f697e567d08595a2e55b5556a184",
    "designp4ai_conditional_scale_phase": "2368193afcf39be8794bedaebacc23db242bf31d4168a55a53d529344661cf98",
    "designp4ai_masked_tensor_product": "ccc840ea04f3d4d7a34f4f23f3fac1b490afcf85af9740f24ebe8e331e69513c",
}
PHASE = "_cond_scale_phase_b"
TENSOR = "masked_mul_karatsuba64"

def digest(module):
    return hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest()

@contextmanager
def install(env, *, owner_sha256):
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == owner_sha256
    phase_source, tensor_source = env.p4ai_sources
    for module in (phase_source, tensor_source):
        assert digest(module) == PINS[module.__name__]
    phase_owner = env.merge_modules.get("67") if "67B" in env.merge_parts else None
    tensor_owner = env.merge_modules.get("68") if "68B" in env.merge_parts else None
    rows = {"phase": [], "tensor": []}
    bindings = []
    receipt = dict(source_sha256=owner_sha256, upstream_pins=PINS, **rows)
    def call(kind, fn, cap, width, builder, *args):
        live = builder.num_allocated_qubits
        before = getattr(builder, "T", None)
        result = fn(builder, *args, max_helpers=cap)
        assert builder.num_allocated_qubits == live
        cost = None if before is None else builder.T - before
        rows[kind].append(dict(cap=cap, fields=width, live=live, exit_live=builder.num_allocated_qubits, raw_T=cost))
        return result
    if phase_owner is not None:
        assert phase_owner.__name__ == D67 and digest(phase_owner) == PINS[D67]
        old = getattr(phase_owner, PHASE)
        original = env.p4ai_original_cspb
        assert original.__module__ == D67 and original.__name__ == PHASE
        if "68" in env.merge_modules:
            assert old.__module__ == D68 and old.__name__ == PHASE + "_68w"
            assert digest(env.merge_modules["68"]) == PINS[D68]
            assert inspect.getclosurevars(old).nonlocals["orig_cspb"] is original
            if hasattr(env, "d68_before"):
                assert env.d68_before["cspb"] is original
        else:
            assert old is original
        def phase(builder, words, masks, mult_on_1, inv_on_1, ctrl_wire, max_helpers=12):
            return call("phase", phase_source._cond_scale_phase_b, max_helpers, len(words),
                        builder, words, masks, mult_on_1, inv_on_1, ctrl_wire)
        bindings.append((phase_owner, PHASE, old, phase))
    if tensor_owner is not None:
        assert tensor_owner.__name__ == D68 and digest(tensor_owner) == PINS[D68]
        old = getattr(tensor_owner, TENSOR)
        assert old.__module__ == D68 and old.__name__ == TENSOR
        def tensor(builder, middle_wire, q1, y2, h2, *, max_helpers=11):
            return call("tensor", tensor_source.masked_mul_karatsuba64, max_helpers, 1,
                        builder, middle_wire, q1, y2, h2)
        bindings.append((tensor_owner, TENSOR, old, tensor))
    for module, name, original, replacement in bindings:
        assert getattr(module, name) is original
        setattr(module, name, replacement)
    try:
        yield receipt
        assert len(rows["phase"]) == (2 if phase_owner is not None else 0)
        assert len(rows["tensor"]) == (12 if tensor_owner is not None else 0)
        receipt["phase_caps"] = dict(Counter(row["cap"] for row in rows["phase"]))
        receipt["tensor_caps"] = dict(Counter(row["cap"] for row in rows["tensor"]))
    finally:
        for module, name, original, replacement in reversed(bindings):
            assert getattr(module, name) is replacement
            setattr(module, name, original)
            assert getattr(module, name) is original
        receipt["originals_restored"] = True
    receipt["status"] = "PASS_P4AI_PRO2_BANKED_BINDINGS"

def confirm(receipt, parts, width):
    assert receipt["status"] == "PASS_P4AI_PRO2_BANKED_BINDINGS" and receipt["originals_restored"]
    if width == 890 and "68B" in parts:
        assert receipt["tensor_caps"] == {11: 12}
        assert all(r["raw_T"] in (None, 55) for r in receipt["tensor"])
    if width == 890 and "67B" in parts and "68B" in parts:
        assert receipt["phase_caps"] == {11: 1, 12: 1}
        assert all(r["raw_T"] in (None, 12) for r in receipt["phase"])

