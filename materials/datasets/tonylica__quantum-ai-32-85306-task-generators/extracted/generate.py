"""Build and check the released Quantum AI circuits in an empty output directory."""
import argparse
import hashlib
import json
import os
import platform
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
TASKS = ('invsqrt', 'dqi', 'chemistry')
SDK = ROOT / 'runtime' / 'kickmix'
SDK_SHA256 = 'c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e'

def digest(stream):
    return hashlib.file_digest(stream, 'sha256').hexdigest()

def members_for(task, manifest):
    if task == 'all':
        return manifest
    if task == 'chemistry':
        return {name: sha for name, sha in manifest.items() if name.startswith('dfthcsos/')}
    name = task + '.kmb'
    return {name: manifest[name]}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task', choices=('all', *TASKS))
    parser.add_argument('--output', type=Path, required=True, help='new output directory')
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 13) or sys.platform != "linux" or platform.machine() != "x86_64":
        parser.error("The bundled Kickmix compiler requires CPython 3.13 on x86-64 Linux.")
    target = args.output.resolve()
    if target.exists():
        parser.error(f'Choose a new output directory. {target} already exists.')
    target.parent.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((ROOT / 'expected_sha256.json').read_text())
    expected = members_for(args.task, manifest)
    env = os.environ.copy()
    with (SDK / 'kickmix.so').open('rb') as f:
        if digest(f) != SDK_SHA256:
            raise ValueError('The bundled Kickmix SDK has a different checksum.')
    env['PYTHONPATH'] = os.pathsep.join([str(SDK), *filter(None, [env.get('PYTHONPATH')])])
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    with tempfile.TemporaryDirectory(prefix='.generate-', dir=target.parent) as scratch:
        work = Path(scratch) / 'output'
        work.mkdir()
        for task in TASKS if args.task == 'all' else (args.task,):
            destination = work / ('dfthcsos' if task == 'chemistry' else task + '.kmb')
            print(f'Building {task}', flush=True)
            subprocess.run([sys.executable, str(ROOT / task / 'build.py'), str(destination)],
                           env=env, check=True)
        produced = {path.relative_to(work).as_posix() for path in work.rglob('*') if path.is_file()}
        if produced != set(expected):
            raise ValueError(f'Build member mismatch: {sorted(produced ^ set(expected))}')
        for name, sha in expected.items():
            with (work / name).open('rb') as f:
                if digest(f) != sha:
                    raise ValueError(f'Generated file has a different SHA-256: {name}')
        if args.task == 'all':
            archive = work / 'submission.zip'
            with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as z:
                for name in sorted(expected):
                    member = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                    member.compress_type = zipfile.ZIP_DEFLATED
                    member.external_attr = 0o100644 << 16
                    with (work/name).open('rb') as src, z.open(member,'w') as dst:
                        shutil.copyfileobj(src, dst, 1 << 20)
            with zipfile.ZipFile(archive) as z:
                if sorted(z.namelist()) != sorted(expected):
                    raise ValueError('Invalid submission.zip member set')
                for name, sha in expected.items():
                    with z.open(name) as f:
                        if digest(f) != sha:
                            raise ValueError(f'Archived file has a different SHA-256: {name}')
        work.rename(target)
    print(f'Verified {len(expected)} scientific files in {target}')

if __name__ == '__main__':
    main()
