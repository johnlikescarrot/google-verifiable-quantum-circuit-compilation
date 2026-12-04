# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Reconstruct the own-code fusion runtime; preserve the pinned base sources."""
from pathlib import Path
import shutil
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PKG = ROOT / 'pkg'
FG = HERE / 'runtime'
FG.mkdir(exist_ok=True)
with ZipFile(PKG / 'fusion/invsqrt_source_v12_q46t11.zip') as archive:
    prefix = 'invsqrt_source/src/'
    for member in archive.infolist():
        if member.filename.startswith(prefix) and not member.is_dir():
            path = FG / member.filename[len(prefix):]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(archive.read(member))
BASE = PKG / 'fusion/t17/generator/base'
POST = PKG / 'fusion/t17/generator/post'
for source, destination in ((BASE/'tools',FG/'tools'),(BASE/'patches',FG/'patches'),
                            (BASE/'fg/tools',FG/'tools'),
                            (BASE/'fg/inputs/takeover_fg',FG),
                            (POST/'tools',FG/'tools'),(POST/'runs',FG/'runs')):
    shutil.copytree(source, destination, dirs_exist_ok=True)
replacements = {
    '@FG_ROOT@': str(FG),
    '/Users/asad.ali/Quantum-Kaggle/research/fusion_takeover_20261112/fg': str(FG),
    '/Users/asad.ali/Quantum-Kaggle/local_team/fusion_gold_20261112': str(FG),
}
for path in FG.rglob('*'):
    if not path.is_file() or path.suffix not in ('.py','.sh') or path.is_relative_to(FG/'work/c10'):
        continue
    original = path.read_text()
    changed = original
    for before, after in replacements.items():
        changed = changed.replace(before, after)
    if changed != original:
        path.write_text(changed)
official = FG / 'work/c10/narrow/base/official'
(official/'kickmix').mkdir(parents=True, exist_ok=True)
(official/'verifier_invsqrt').mkdir(parents=True, exist_ok=True)
shutil.copy2(PKG/'competition/kickmix/kickmix.so', official/'kickmix/kickmix.so')
for name in ('__init__.py','nr_reference_circuit.py','verify_submission_invsqrt.py'):
    source = PKG / 'competition/verifiers/invsqrt' / name
    if source.exists():
        shutil.copy2(source, official/'verifier_invsqrt'/name)
print(FG)
