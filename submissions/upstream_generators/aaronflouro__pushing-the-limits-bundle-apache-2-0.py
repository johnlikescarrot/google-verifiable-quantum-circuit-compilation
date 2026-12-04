
# %% [markdown] (cell 0)
# # VQCC | 33.62172 bundle (Apache-2.0)
# 
# This notebook writes our submission (Kaggle ref 59261581, public score **33.62172**) to `/kaggle/working/submission.zip`.
# The bundle is in the dataset `aaronflouro/vqcc-33-62172-bundle` (original zip SHA-256 `8ad8ecbd7ce0f61abeaaae849d93c7ce86a9a7ac509bf2d6f2321f3eca1a5d01`; stored as submission_zip.bin so Kaggle does not extract it; the notebook checks the hash and copies it).
# 
# | Task | Circuit | Cost on the shipped verifier |
# |---|---|---|
# | invsqrt | `19ac00a3`, 36 qubits | J 60,127.79 (1,433.25 Toffolis, 4.5 T, 33 rotations) |
# | dqi | `4b572141`, 900 qubits | Tony Li's public circuit |
# | dfthcsos | 3,225 loaders/pass, Q 405, T 12,872, lambda_eff 46.865644 | 244,318,102.78 |
# 
# **Credits** (all Apache-2.0; see NOTICE.txt in the dataset):
# - invsqrt: Elias T.-H. Shieh's deferred phase repair and second pass on maoxin123's 36-qubit `c52e0b94`, re-implemented from the edits published in goodpjw2008's notebook, plus our own Win A edit. Upstream: Syed Asad Ali, Team ThemBones, Rithvik Redrouthu, varianceofx, evgendvorkin.
# - dqi: Tony Li (tonylica), on Team ThemBones' designs (upstream Syed Asad Ali), via alex chilton's portfolio notebook.
# - chemistry: our own table and loaders; the dead-word block synthesis follows goodpjw2008's public description, extended with our own loader compilers and a weight re-solve.

# %% [code] (cell 1)
import glob, hashlib, shutil
src = glob.glob('/kaggle/input/**/submission_zip.bin', recursive=True)[0]
digest = hashlib.sha256(open(src, 'rb').read()).hexdigest()
assert digest == '8ad8ecbd7ce0f61abeaaae849d93c7ce86a9a7ac509bf2d6f2321f3eca1a5d01', digest
shutil.copy(src, '/kaggle/working/submission.zip')
print('wrote /kaggle/working/submission.zip', digest)

