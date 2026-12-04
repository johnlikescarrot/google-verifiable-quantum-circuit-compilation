
# %% [markdown] (cell 0)
# # Quantum AI 32.85306 Ready
# 
# Rebuild the 32.85306 release from the [task generators, version 2](https://www.kaggle.com/datasets/tonylica/quantum-ai-32-85306-task-generators/versions/2). The build assembles Invsqrt and DQI, compiles the 15 Chemistry angle loaders, and writes the Chemistry coefficient archive from its numerical inputs. It checks all 18 files against the release before placing `submission.zip` in Output.
# 
# **Credit** · Team ThemBones for the underlying circuit designs. [Milestone notebook](https://www.kaggle.com/code/danishlynxthembones/gift-from-thembones-vqcc-31-67924) · [Generator dataset](https://www.kaggle.com/datasets/danishlynxthembones/vqcc-thembones-milestone-generators)

# %% [markdown] (cell 1)
# ## Check the generator files

# %% [code] (cell 2)
import hashlib
import json
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

INPUT = Path('/kaggle/input')
WORK = Path('/kaggle/working')
slug = 'quantum-ai-32-85306-task-generators'
mounts = (INPUT / 'datasets' / 'tonylica' / slug, INPUT / slug)
for mount in mounts:
    matches = [path.parent for path in mount.glob('**/generate.py')
               if (path.parent / 'expected_sha256.json').is_file()]
    if len(matches) == 1:
        kit = matches[0]
        break
else:
    matches = [path.parent for path in INPUT.glob('**/generate.py')
               if slug in path.parts and (path.parent / 'expected_sha256.json').is_file()]
    if len(matches) != 1:
        raise RuntimeError(f'Cannot locate the generator dataset {slug}')
    kit = matches[0]

def file_sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

files = sorted((path.relative_to(kit).as_posix(), file_sha256(path))
               for path in kit.rglob('*') if path.is_file()
               and not any(part.startswith('.') or part == '__pycache__'
                           for part in path.relative_to(kit).parts))
fingerprint = hashlib.sha256(''.join(f'{name}\t{digest}\n' for name, digest in files).encode()).hexdigest()
if fingerprint != '50be321af83901e46476b55c7b1faedf60510f971abc495c02aa41f8c9b87e42' or file_sha256(kit / 'expected_sha256.json') != '192853425ad64fd80ecc07aa904dc55b2adf53c7c3dff2cdce81babdb6eed9ce':
    raise ValueError('The mounted generators differ from the pinned dataset version')
expected = json.loads((kit / 'expected_sha256.json').read_text())
print(f'Verified {len(files)} generator files.')


# %% [markdown] (cell 3)
# ## Generate Invsqrt, DQI and Chemistry

# %% [code] (cell 4)
python = sys.executable if sys.version_info[:2] == (3, 13) else shutil.which('python3.13')
if not python:
    raise RuntimeError('The bundled Kickmix compiler requires Python 3.13 on x86-64 Linux.')
with tempfile.TemporaryDirectory(dir=WORK) as scratch:
    build = Path(scratch) / 'build'
    subprocess.run([python, str(kit / 'generate.py'), 'all', '--output', str(build)], check=True)
    archive = build / 'submission.zip'
    with zipfile.ZipFile(archive) as z:
        if len(z.namelist()) != 18 or sorted(z.namelist()) != sorted(expected):
            raise ValueError('Unexpected submission members')
        for name, digest in expected.items():
            with z.open(name) as entry:
                if hashlib.file_digest(entry, 'sha256').hexdigest() != digest:
                    raise ValueError(f'Unexpected circuit or coefficient file: {name}')
    output = WORK / 'submission.zip'
    os.replace(archive, output)
print(f'{output.name}: all 18 release files matched; {output.stat().st_size:,} bytes.')
print('ZIP SHA-256:', file_sha256(output))

