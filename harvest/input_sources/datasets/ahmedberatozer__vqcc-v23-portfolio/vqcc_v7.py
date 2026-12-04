# SPDX-License-Identifier: Apache-2.0
"""Assemble the version-7 submission of 'Quantum AI - DF-THC Group Compression'.

Every component is located by its SHA-256, either as a file in the attached inputs or as a member of a
submission.zip found there, copied into the submission folder and checked again after the copy. The table
PINS (written by make_public_v7.py) names the expected digest of every output file.
"""
from __future__ import annotations

import hashlib
import shutil
import zipfile
from pathlib import Path

PINS: dict[str, str] = {
    'dfthcsos/angle_k_0.kmb': 'ec7f688960a6159917105a2c4306bb1082434274d86a2badc98992228bd06ba1',
    'dfthcsos/angle_k_1.kmb': 'b32d4bdb316d2a650f2db98820ee078c0af6b536f51eefe4743a96bd19864856',
    'dfthcsos/angle_k_10.kmb': '4563c8ed5078c37129e8dc0ab48af330219b00ba3b7fca48d1c9f45a80a138d3',
    'dfthcsos/angle_k_11.kmb': 'ce959dfe543e87123a34abe80059be6010585d1ab827d1df55dfe7fc89270d1d',
    'dfthcsos/angle_k_12.kmb': 'dda0fa8c5717472bc1da8d08d4ad7d59f53f72b0f86a667b1e8511b2eace2fda',
    'dfthcsos/angle_k_13.kmb': 'ad1eb01452c2e91319b459ab7f80b5d1d7f76cbcdeaf207cac897818ee18cdcd',
    'dfthcsos/angle_k_14.kmb': 'd2c9cb2d2aafd602a0200a6daf599a34123fdd2a6037874cc3b4c43a3995ea96',
    'dfthcsos/angle_k_2.kmb': '96d2492ddc8b20b280ddd29972309a2f2a6a780a384fd46fd0712809dfca7db0',
    'dfthcsos/angle_k_3.kmb': 'af2d7e047b1f557cc3d485dde4a40c3673ddcf8d353ec723a025bc0647d80c85',
    'dfthcsos/angle_k_4.kmb': '18debcd3e8aeb27961a419b8c392778808afe3fd1b43dc337b0e2694fb90e43c',
    'dfthcsos/angle_k_5.kmb': '488bbf426a57bb2c849822922a33c4bc6b2bab329cc9fa7b002cb4f1d84a957d',
    'dfthcsos/angle_k_6.kmb': '6877754baf31b84a7d91e9e6103067fc1049267811162aa9698d47ce2591e52c',
    'dfthcsos/angle_k_7.kmb': '13b87acfb0ff2ff09290eda4f9c33ed7c7098490e8925fda0d88010ec354421e',
    'dfthcsos/angle_k_8.kmb': '8f45c1ef866be337c7379e11baa17f7078809872587a63f6a5e03f87d4906482',
    'dfthcsos/angle_k_9.kmb': 'b0d0646f6a58c6153f2811ae7850429082a2c52a829d489f5f770e01f97366de',
    'dfthcsos/submission.npz': 'ddce9a5bd7d67969e9b7ba4266fe1ae4c8946344553a6dbb7e1355d657bfc397',
    'dqi.kmb': '993c70386a3dde6664ecea36315db3aa60fb18a96dc714a18160cae3472378db',
    'invsqrt.kmb': 'af4698478fbad775a5a271690cf4c2d8783caf0b8d12048106d1973c4ac6862e',
}


def sha(path: Path) -> str:
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def _zip_sha(z: zipfile.ZipFile, name: str) -> str:
    h = hashlib.sha256()
    with z.open(name) as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def index_inputs(roots: list[Path], suffixes=('.kmb', '.npz')) -> dict[str, tuple]:
    """Map SHA-256 -> ('file', path) or ('zip', archive, member) for every candidate under `roots`."""
    found: dict[str, tuple] = {}
    for root in roots:
        for p in Path(root).rglob('*'):
            if not p.is_file():
                continue
            if p.suffix in suffixes:
                found.setdefault(sha(p), ('file', p))
            elif p.suffix == '.zip':
                try:
                    with zipfile.ZipFile(p) as z:
                        for name in z.namelist():
                            if name.endswith(suffixes):
                                found.setdefault(_zip_sha(z, name), ('zip', p, name))
                except zipfile.BadZipFile:
                    pass
    return found


def build(sub: Path, roots: list[Path]) -> dict[str, str]:
    """Write every pinned file into `sub`; return {output path: source description}."""
    sub = Path(sub)
    found = index_inputs([Path(r) for r in roots])
    origin = {}
    for out, digest in PINS.items():
        if digest not in found:
            raise FileNotFoundError(f'{out}: no input with SHA-256 {digest}')
        dst = sub / out
        dst.parent.mkdir(parents=True, exist_ok=True)
        src = found[digest]
        if src[0] == 'file':
            shutil.copyfile(src[1], dst)
            origin[out] = str(src[1])
        else:
            with zipfile.ZipFile(src[1]) as z, z.open(src[2]) as f, open(dst, 'wb') as g:
                shutil.copyfileobj(f, g, 1 << 22)
            origin[out] = f'{src[1]}::{src[2]}'
        got = sha(dst)
        if got != digest:
            raise AssertionError(f'{out}: SHA-256 {got} != pinned {digest}')
    return origin
