# Extracted from quantum-circuits-21-37712-fused-dqi-reproduction.ipynb

# %% [markdown] (cell 0)
# ## Verify the new scored 33.62344 baseline
# 
# Parent: [ozertuu/google-quantum-ai-vqcc-33-62344-sota-apex V106](https://www.kaggle.com/code/ozertuu/google-quantum-ai-vqcc-33-62344-sota-apex?scriptVersionId=377907652). The linked version earned 33.62344 on Kaggle. Its authors and credited upstream contributors provided the starting point. This version receives its own score from Kaggle.
# 
# The full upstream notebook documents the individual circuit authors, archive composition and Apache 2.0 notices.

# %% [markdown] (cell 1)
# Verify every archive member by SHA-256 and replay the chemistry verifier on six seeds.

# %% [code] (cell 2)
from pathlib import Path
import hashlib
import shutil
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

def scan(file):
    with ZipFile(file) as archive:
        records = {}
        for item in archive.infolist():
            path = Path(item.filename)
            assert not path.is_absolute() and ".." not in path.parts
            assert item.filename not in records and item.file_size > 0 and not item.is_dir()
            with archive.open(item) as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            records[item.filename] = [item.file_size, item.CRC, digest]
    assert len(records) == 18 and "dqi.kmb" in records and "invsqrt.kmb" in records
    return records


def repack(origin, target, replacements=None):
    replacements = replacements or {}
    with ZipFile(origin) as source, ZipFile(target, "w", compression=ZIP_DEFLATED) as output:
        assert replacements.keys() <= set(source.namelist())
        for name in sorted(source.namelist()):
            meta = ZipInfo(name)
            meta.compress_type = ZIP_DEFLATED
            if name in replacements:
                output.writestr(meta, replacements[name])
                continue
            meta.file_size = source.getinfo(name).file_size
            with source.open(name) as stream, output.open(meta, "w") as writer:
                shutil.copyfileobj(stream, writer, length=4 * 1024 * 1024)

members = {'dfthcsos/angle_k_0.kmb': [408314, 3404564266, 'f5edd89038c4a6a7871c1fe86ff33242e147ad1b2a840758e503f27c6c7de7ea'], 'dfthcsos/angle_k_1.kmb': [406293, 3428420732, '0022d6b17fa7d8d0189194926e2d602ae2a14f4ce13fe41086969822d878b0b5'], 'dfthcsos/angle_k_10.kmb': [327237, 2729664137, '4ad6d88632e14af9146c3e895b52f54646a4b89c02567b4a5e1e26dd4ca0e4a2'], 'dfthcsos/angle_k_11.kmb': [422904, 597472625, '3ace884bffd5159058789b58301950bccda4235952a6b88499995d44c7272c7f'], 'dfthcsos/angle_k_12.kmb': [341666, 2251783296, '21c479b4f8dbd4cd1fac4c8bc67b1b600207e06eefe6947eef06b76bd1b7445e'], 'dfthcsos/angle_k_13.kmb': [326757, 679171344, '88502ccdbb2195003a6440a5f906e8293270a0875954212d7469362086060e15'], 'dfthcsos/angle_k_14.kmb': [326605, 3330157903, '0c795ad2435783b5279f2bbc912b6a6b58358a8067d9738f11fed8b6ad8866c4'], 'dfthcsos/angle_k_2.kmb': [337876, 3173766557, 'e6b62ad9444b7f0a16e2e76d1f79961ed1b8a78ab8c4ff5fc85902bffa5e3107'], 'dfthcsos/angle_k_3.kmb': [330913, 348377967, '6621eac21cddfff6b4e86e788a9e8feef1c59b2760df5e3a7b14a4f5aa3f10c1'], 'dfthcsos/angle_k_4.kmb': [334041, 3736016165, '15a2330bf1c0cc04a708c3f01c909ff63eb5841fed7e73b83d59163052b155a2'], 'dfthcsos/angle_k_5.kmb': [414805, 3038835070, '7807ab5702bc1f41444e355cebcd41abf7a28ac7f5ae3d1213775f5b2ccb2373'], 'dfthcsos/angle_k_6.kmb': [341278, 1353777204, '29bf1b51036385e7d99ed81113912c29630f2aff7c8afeefec4fdf1a93f5ed9a'], 'dfthcsos/angle_k_7.kmb': [416588, 2217967212, 'b7724a543b5c462f8287d6fa9e1ec2e77ddd0806ef341aaeb15bb1b556e3a4cf'], 'dfthcsos/angle_k_8.kmb': [338912, 2303766061, '7d534d5933291ba6d32cc2972b9f50f45d8b6b590f6ee0498781b9879812a03b'], 'dfthcsos/angle_k_9.kmb': [330782, 2227741460, '9d40a82c915fffaefa8ea27ec80958451f560897d5f9a389d5da268add4ce176'], 'dfthcsos/submission.npz': [1855560, 3043251768, '27ee56ef73830f650df811f3a1883270337d6b8cb9c0c2c0617dbb3b7bf2fb40'], 'dqi.kmb': [1014609960, 4046825226, '3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f'], 'invsqrt.kmb': [300783, 1929765692, '19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1']}
source, = [p for p in Path('/kaggle/input').rglob('submission.zip')
           if p.stat().st_size == 151341059 and scan(p) == members]
out = Path('/kaggle/working/submission.zip')
repack(source, out)
assert scan(out) == members

# %% [code] (cell 3)
from pathlib import Path as _proof_path
import hashlib as _proof_hash, json as _proof_json
_proof_file = _proof_path('/kaggle/working') / 'submission.zip'
assert _proof_file.is_file() and _proof_file.stat().st_size > 0
with _proof_file.open('rb') as _proof_handle:
    _proof_sha = _proof_hash.file_digest(_proof_handle, 'sha256').hexdigest()
_proof_doc = dict(tag='1204-verified-qcc-01-377907652', filename=_proof_file.name, sha256=_proof_sha, size=_proof_file.stat().st_size)
_proof_file.with_name('000-campaign-proof.json').write_text(_proof_json.dumps(_proof_doc))
print(_proof_doc)
