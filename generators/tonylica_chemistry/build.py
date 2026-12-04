#!/usr/bin/env python3
import hashlib
from pathlib import Path
import struct
import sys
import numpy as np

ROOT = Path(__file__).resolve().parent
PARAMETERS = ROOT / "parameters"
LOADERS = ROOT / "loaders_kmx"
EDITS = ROOT / "angle_word_edits.tsv"
SUMS = ROOT / "SHA256SUMS"
KICKMIX_SHA256 = "c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e5005e"

ARRAY_SPECS = [
    ("H1_I", (), np.float32),
    ("H2_I", (9, 46), np.float64),
    ("Hsym_lower", (2926,), np.float32),
    ("U", (9, 127, 76), np.float64),
    ("W", (9, 127, 46), np.float64),
    ("angle_words", (1219, 75), np.int64),
    ("tree_edges", (75, 2), np.int64),
]


def load_arrays():
    arrays = {}
    for name, shape, dtype in ARRAY_SPECS:
        data = np.loadtxt(PARAMETERS / f"{name}.txt", dtype=dtype)
        arrays[name] = data.reshape(shape)
    edits = np.loadtxt(EDITS, dtype=np.int64, skiprows=1)
    arrays["angle_words"][edits[:, 0], edits[:, 1]] = edits[:, 2]
    return arrays


def npy_bytes(arr):
    descr = "<f4" if arr.dtype == np.float32 else "<f8" if arr.dtype == np.float64 else "<i8"
    shape = repr(arr.shape) if len(arr.shape) != 1 else f"({arr.shape[0]},)"
    header = f"{{'descr': '{descr}', 'fortran_order': False, 'shape': {shape}, }}".encode("latin1")
    pad = (64 - ((10 + len(header) + 1) % 64)) % 64
    header = header + (b" " * pad) + b"\n"
    prefix = b"\x93NUMPY\x01\x00" + struct.pack("<H", len(header))
    return prefix + header + np.ascontiguousarray(arr, dtype=descr).tobytes()


def write_deterministic_npz(path, arrays):
    import zipfile
    with zipfile.ZipFile(path, "w") as zf:
        for name, _, _ in ARRAY_SPECS:
            info = zipfile.ZipInfo(f"{name}.npy", date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_STORED
            info.create_system = 3
            info.external_attr = 0o600 << 16
            zf.writestr(info, npy_bytes(arrays[name]))


def build_loaders(out_dir):
    import kickmix
    for idx in range(15):
        circuit = kickmix.Circuit.from_file(str(LOADERS / f"angle_k_{idx}.kmx"))
        circuit.to_file(str(out_dir / f"angle_k_{idx}.kmb"))
