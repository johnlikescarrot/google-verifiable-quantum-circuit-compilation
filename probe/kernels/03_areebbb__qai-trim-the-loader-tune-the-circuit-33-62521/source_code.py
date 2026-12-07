from pathlib import Path
from IPython.display import Markdown, display
from matplotlib.colors import ListedColormap
import hashlib
import json
import matplotlib.pyplot as plt
import numpy as np
import zipfile

INPUT = Path("/kaggle/input")
OUTPUT = Path("/kaggle/working")
source = next(INPUT.glob("notebooks/dennis6886/*fused-dqi-reproduction*/submission.zip"))
v56_hashes = {
    "invsqrt.kmb": "19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1",
    "dqi.kmb": "3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f",
    "dfthcsos/angle_k_0.kmb": "f5edd89038c4a6a7871c1fe86ff33242e147ad1b2a840758e503f27c6c7de7ea",
    "dfthcsos/angle_k_1.kmb": "0022d6b17fa7d8d0189194926e2d602ae2a14f4ce13fe41086969822d878b0b5",
    "dfthcsos/angle_k_2.kmb": "e6b62ad9444b7f0a16e2e76d1f79961ed1b8a78ab8c4ff5fc85902bffa5e3107",
    "dfthcsos/angle_k_3.kmb": "6621eac21cddfff6b4e86e788a9e8feef1c59b2760df5e3a7b14a4f5aa3f10c1",
    "dfthcsos/angle_k_4.kmb": "15a2330bf1c0cc04a708c3f01c909ff63eb5841fed7e73b83d59163052b155a2",
    "dfthcsos/angle_k_5.kmb": "7807ab5702bc1f41444e355cebcd41abf7a28ac7f5ae3d1213775f5b2ccb2373",
    "dfthcsos/angle_k_6.kmb": "29bf1b51036385e7d99ed81113912c29630f2aff7c8afeefec4fdf1a93f5ed9a",
    "dfthcsos/angle_k_7.kmb": "b7724a543b5c462f8287d6fa9e1ec2e77ddd0806ef341aaeb15bb1b556e3a4cf",
    "dfthcsos/angle_k_8.kmb": "7d534d5933291ba6d32cc2972b9f50f45d8b6b590f6ee0498781b9879812a03b",
    "dfthcsos/angle_k_9.kmb": "9d40a82c915fffaefa8ea27ec80958451f560897d5f9a389d5da268add4ce176",
    "dfthcsos/angle_k_10.kmb": "4ad6d88632e14af9146c3e895b52f54646a4b89c02567b4a5e1e26dd4ca0e4a2",
    "dfthcsos/angle_k_11.kmb": "3ace884bffd5159058789b58301950bccda4235952a6b88499995d44c7272c7f",
    "dfthcsos/angle_k_12.kmb": "21c479b4f8dbd4cd1fac4c8bc67b1b600207e06eefe6947eef06b76bd1b7445e",
    "dfthcsos/angle_k_13.kmb": "88502ccdbb2195003a6440a5f906e8293270a0875954212d7469362086060e15",
    "dfthcsos/angle_k_14.kmb": "0c795ad2435783b5279f2bbc912b6a6b58358a8067d9738f11fed8b6ad8866c4",
    "dfthcsos/submission.npz": "27ee56ef73830f650df811f3a1883270337d6b8cb9c0c2c0617dbb3b7bf2fb40"
}

def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

loaders = [f"dfthcsos/angle_k_{i}.kmb" for i in range(15)]
members = ["invsqrt.kmb", "dqi.kmb", *loaders, "dfthcsos/submission.npz"]
ZIP_SHA256 = sha256(source)
expected = "d779eb0ac65faf576b9946ba2fb8d9684df0e719397dfb6d044d9a7832a82d78"
assert ZIP_SHA256 == expected, f"Expected Dennis V74 archive, found {ZIP_SHA256}"
v58_hashes = dict(v56_hashes)
v58_hashes["dqi.kmb"] = "0af13d330e757dbf0acf8f1fd1a44a04483191877a1f359dff1463cb06e84c44"
v58_hashes[members[-1]] = "738527f3287ca96d8083c56514931e71eed9496be7dadbdc3b400f6dbb3ca137"
with zipfile.ZipFile(source) as archive:
    assert len(archive.namelist()) == 18 and set(archive.namelist()) == set(members)
    hashes = {}
    for name in members:
        with archive.open(name) as stream:
            hashes[name] = hashlib.file_digest(stream, "sha256").hexdigest()
changed = [int(hashes[name] != v58_hashes[name]) for name in members]

INK, BLUE, TEAL, MUTED = "#172a3a", "#44688a", "#007e75", "#566777"
plt.rcParams.update({
    "figure.facecolor": "white", "axes.facecolor": "white", "font.size": 10,
    "text.color": INK, "axes.labelcolor": INK, "axes.titlecolor": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": "#e5edf2", "grid.linewidth": .8, "axes.axisbelow": True,
})

def show(fig, name):
    fig.savefig(OUTPUT / name, dpi=160, facecolor="white", bbox_inches="tight")
    plt.show()
    plt.close(fig)

fig, ax = plt.subplots(figsize=(11.5, 2.05), layout="constrained")
ax.imshow([changed], cmap=ListedColormap(["#dce9f3", "#a0d9cf"]), vmin=0, vmax=1, aspect="auto")
labels = ["InvSqrt", "DQI", *[str(i) for i in range(15)], "Weights"]
ax.set_xticks(range(18), labels, rotation=45, ha="right")
ax.set_yticks([])
ax.set_title("18 archive members · changes from V58", loc="left", fontweight="bold", pad=12)
ax.set_xlabel("Loader batch number or archive component")
for i in range(18):
    ax.text(i, 0, "✓", color=TEAL if changed[i] else BLUE, ha="center", va="center", fontsize=13)
ax.grid(False)
for spine in ax.spines.values():
    spine.set_visible(False)
show(fig, "01-archive-audit.png")
display(Markdown("**Readout.** The source ZIP matches the SHA-256 published by Dennis. Teal marks members whose bytes differ from V58."))


# %%

import os
import shutil
import subprocess
import sys
import tempfile
from time import perf_counter

V54_COST = 244296665.54719472
V56_COST = 244296642.64063591
V58_COST = 244296642.56831339
competition = next(
    p.parents[2] for p in INPUT.rglob("FeMoCo76o113e.fcidump")
    if p.parent.parent.name == "verifiers"
)
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    verifier = Path(shutil.copytree(competition / "verifiers", work / "verifiers"))
    chemistry = work / "chemistry"
    chemistry.mkdir()
    with zipfile.ZipFile(source) as archive:
        for name in members[2:]:
            (chemistry / Path(name).name).write_bytes(archive.read(name))
    with np.load(chemistry / "submission.npz", allow_pickle=False) as factor:
        weight_zeros = int(np.count_nonzero(factor["W"] == 0))
    environment = dict(os.environ, PYTHONPATH=f"{competition / 'kickmix'}:{verifier}",
                       OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    start = perf_counter()
    run = subprocess.run([sys.executable, str(verifier / "dfthcsos" / "verify.py"), str(chemistry),
                          "--salt", "v59-independent-chemistry"], cwd=verifier, env=environment,
                         capture_output=True, text=True, check=True)
    elapsed = perf_counter() - start
result = json.loads(run.stdout[run.stdout.index("{"):])
assert result["status"] == "PASS"
assert abs(result["score"] - 244258787.432499) < .01
assert result["score"] < V58_COST
assert (result["toffoli_count"], result["num_qubits"]) == (12870, 405)
archive_path = OUTPUT / "submission.zip"
shutil.copyfile(source, archive_path)
assert sha256(archive_path) == ZIP_SHA256
notice = INPUT / "datasets/syed3000/vqcc-own-circuit-portfolio/NOTICE"
shutil.copyfile(notice, OUTPUT / "NOTICE")
(OUTPUT / "chemistry-verification.json").write_text(
    json.dumps({"zip_sha256": ZIP_SHA256, "member_hashes": hashes, "wall_seconds": elapsed,
                "weight_zeros": weight_zeros, "official": result}, indent=2)
)

metric = result["metrics"]
fig, ax = plt.subplots(figsize=(9, 2.7), layout="constrained")
headroom = np.array([.02-metric["error_1"], .02-metric["error_2"], metric["E_gap"]-3.914898])*1e12
bars = ax.barh(["Reconstruction error 1", "Reconstruction error 2", "Energy-gap floor"], headroom, color=TEAL)
ax.invert_yaxis()
ax.set_xlim(0, max(headroom)*1.25)
ax.bar_label(bars, labels=[f"{x:.1f}" for x in headroom], padding=6, color=INK)
ax.set_xlabel("Headroom (picohartree)")
ax.set_title(f"Official chemistry verifier: PASS · {elapsed:.1f} seconds on this run", loc="left", fontweight="bold")
ax.grid(axis="y", visible=False)
show(fig, "02-verifier-headroom.png")
display(Markdown("**Readout.** Every bar clears its threshold, but the margins are only tens of picohartree. The exact stored coefficients matter."))

display(Markdown(r"""## Isolate the coefficient refit

The earlier portfolios used 12,872 Toffolis per block. Dennis’s V74 uses the 3,224-CCX-per-pass loader and a tighter coefficient fit. The objective depends on a one-norm, whose slope changes when a coefficient crosses zero. The source first uses a smooth approximation to search through that region, then checks candidates with the original metric. The preceding continuation held a nearly zero one-body eigenvalue at zero. V53 alternated exact Givens rotations with eigenvalue-held refits. V54 replayed small gauge rotations on the accuracy-margin refit. V56 reproduces an orthant-wise L-BFGS refit on the exact one-norm. Zero coefficients stay fixed unless releasing them lowers the objective. The independent verifier measures the full chemistry cost after that refit.

The chart uses savings from the first archive on these loaders, so the small coefficient-only improvements remain readable."""))
costs = np.array([244318102.78,244316574.14,244309440.86,244302831.70,244298424.42,244297358.41,244297118.60,V54_COST,V56_COST,V58_COST,result["score"]])
labels = ["Bundle", "Weight refit", "Gauge + refit", "HW-32", "Smoothed norm", "Zero eigenvalue", "Rotated channels", "V54 · accuracy margin", "V56 · exact one-norm", "V58 · zero-kick refit", "V59 · Dennis V74"]
saving = costs[0]-costs
fig, ax = plt.subplots(figsize=(10.5, 3.15), layout="constrained")
b = ax.barh(labels, saving, color=[BLUE]*(len(labels)-1)+[TEAL])
ax.invert_yaxis()
ax.set_xlim(0,max(saving)*1.19)
ax.bar_label(b, labels=[f"{s:,.0f}" for s in saving], padding=5)
ax.set_xlabel("Chemistry cost saved vs. initial bundle (lower raw cost is better)")
ax.set_title("Chemistry costs across loader and coefficient revisions", loc="left", fontweight="bold")
ax.grid(axis="y", visible=False)
show(fig, "03-fixed-loader-refit.png")
display(Markdown("**Readout.** The fixed-loader series shows the large early gains and the diminishing returns from later refits. The latest bar uses the fresh official verification result. Earlier costs are recorded receipts."))

fig = plt.figure(figsize=(11, 6.2), layout="constrained")
grid = fig.add_gridspec(2, 2, height_ratios=[.9, 1.15])
flow, cost_ax, margin_ax = fig.add_subplot(grid[0, :]), fig.add_subplot(grid[1, 0]), fig.add_subplot(grid[1, 1])
flow.set(xlim=(0, 1), ylim=(0, 1))
flow.axis("off")
flow.set_title("What changed in Dennis’s V74", loc="left", fontweight="bold", fontsize=15)
stages = [
    (.16, "One fewer CCX per loader pass", "3,225 → 3,224 CCX", "#e7eff7"),
    (.50, "Refit the coefficients", "Use a 5e-7 error margin", "#e7eff7"),
    (.84, "Check the new candidate", "Measure exact cost and all\nthree verifier margins", "#ddf1eb"),
]
for x, heading, details, fill in stages:
    flow.text(x, .58, heading + "\n" + details, ha="center", va="center", linespacing=1.5,
              fontsize=10.1, bbox={"boxstyle": "round,pad=.65", "facecolor": fill, "edgecolor": "none"})
for start, end in [(.28, .38), (.62, .72)]:
    flow.annotate("", (end, .58), (start, .58), arrowprops={"arrowstyle": "->", "color": BLUE, "lw": 1.8})
flow.text(.5, .08, "12,870 Toffolis per block   ·   405 qubits", ha="center", color=MUTED)

baseline = V58_COST
saved = baseline - result["score"]
cost_ax.barh(["V58 · zero-kick refit", "V59 · Dennis V74"], [0, saved], color=[BLUE, TEAL], height=.5)
cost_ax.invert_yaxis()
cost_ax.scatter(0, 0, s=28, color=BLUE, zorder=3, clip_on=False)
cost_ax.set(xlim=(0, saved*1.32), xlabel="Cost saved vs. V58")
cost_ax.text(saved+saved*.04, 1, f"{saved:,.2f}", va="center", fontweight="bold", color=TEAL)
cost_ax.set_title("Cost falls with the loaders fixed", loc="left", fontweight="bold")
cost_ax.grid(axis="y", visible=False)

bars = margin_ax.barh(["Error 1", "Error 2", "Energy gap"], headroom, color=BLUE, height=.5)
margin_ax.invert_yaxis()
margin_ax.set(xlim=(0, max(headroom)*1.24), xlabel="Distance above pass boundary (picohartree)")
margin_ax.bar_label(bars, labels=[f"{v:.1f}" for v in headroom], padding=5)
margin_ax.set_title("All three checks clear the boundary", loc="left", fontweight="bold")
margin_ax.grid(axis="y", visible=False)
show(fig, "05-gauge-continuation.png")
display(Markdown(f"**Readout.** The Dennis V74 archive saves **{saved:,.2f}** in chemistry cost against V58. The verified factor has **{weight_zeros:,}** exact zeros in its main coefficient tensor. The right panel shows its verifier headroom."))


# %%

steps = [1e-6,1e-5,1e-4,1e-3,5e-3,1e-2]
gaps = [3.9148979998280993,3.9148979981109733,3.9148979809360753,
        3.9148978091398021,3.9148970455607923,3.9148960909624293]
scores = np.array([33.62245,33.62252,33.62285,33.62307,33.62335,33.62340,33.62341,33.62343,33.62344,33.62347])
names = ["V45","V46","V47","V48","V49","V50","V53","V54","V56","V58"]

fig, (a,b) = plt.subplots(1,2,figsize=(11.5,3.4),layout="constrained")
a.plot(steps, (3.914898-np.array(gaps))*1e9, "o-", color=BLUE)
a.set(xscale="log",yscale="log",xlabel="Reverse weight step (magnitude)",ylabel="Deficit below gap floor (nanohartree)")
a.set_title("Earlier refit · six failed steps", loc="left", fontweight="bold")
delta = (scores-scores[0])*1000
b.axhline(0,color=MUTED,lw=1)
b.plot(names,delta,color=BLUE,lw=1.4)
b.scatter(names[:-1],delta[:-1],color=BLUE,label="This notebook")
b.scatter(names[-1:],delta[-1:],color=TEAL,s=65,label="Verified V58")
b.scatter(["Dennis V74"],[(33.62520-scores[0])*1000],facecolors="white",edgecolors=TEAL,s=65,label="Scored source V74",zorder=5)
b.set_ylim(-.08,3.05)
b.set_ylabel("Public score gain vs. V45 (×10⁻³)")
b.set_title("Verified portfolio progression", loc="left", fontweight="bold")
b.legend(loc="upper left",frameon=False)
show(fig,"04-errors-and-selection.png")
display(Markdown(f"""**Readout.** The earlier reverse direction fails even at the smallest step. The recent portfolios improve the reported public score by small increments, so I retain the verified circuit files and report Kaggle’s score separately from the local check.

| Candidate | Kaggle public score | Official chemistry cost | Verification evidence |
|---|---:|---:|---|
| V48 · HW-32 | 33.62307 · this notebook | 244,302,831.70 | Prior independent receipt |
| V49 · smoothed norm | 33.62335 · this notebook | 244,298,424.42 | Prior independent receipt |
| V50 · zero eigenvalue | 33.62340 · this notebook | 244,297,358.41 | Prior independent receipt |
| V53 · rotated channels | 33.62341 · this notebook | 244,297,118.60 | Prior independent receipt |
| V54 · accuracy margin + seven rotations | 33.62343 · this notebook | 244,296,665.54719 | Prior independent receipt |
| V56 · exact one-norm | 33.62344 · this notebook | 244,296,642.64063591 | Prior independent receipt |
| V58 · V7 archive replay | 33.62347 · this notebook | 244,296,642.56831339 | Prior independent receipt |
| V59 · Dennis V74 reproduction | 33.62520 · dennis6886 | {result['score']:,.8f} | Fresh independent chemistry, {elapsed:.1f} s |
"""))


# %%

# Reproduce the chemistry crossover from two pinned, attributed archives.
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib, json, os, shutil, subprocess, sys, zipfile
import matplotlib.pyplot as plt

inputs = Path("/kaggle/input")
out = Path("/kaggle/working")
dennis = next(inputs.glob("notebooks/dennis6886/*fused-dqi-reproduction*/submission.zip"))
parent = next(inputs.glob("notebooks/goodpjw2008/*past-the-one-norm*/submission.zip"))
factor = "dfthcsos/submission.npz"
assert hashlib.sha256(dennis.read_bytes()).hexdigest() == "d779eb0ac65faf576b9946ba2fb8d9684df0e719397dfb6d044d9a7832a82d78"
with zipfile.ZipFile(parent) as donor:
    coefficients = donor.read(factor)
assert hashlib.sha256(coefficients).hexdigest() == "738527f3287ca96d8083c56514931e71eed9496be7dadbdc3b400f6dbb3ca137"
comp = next(inputs.glob("competitions/google-verifiable-quantum-circuit-compilation"))
with TemporaryDirectory() as directory:
    work = Path(directory)
    verifier = Path(shutil.copytree(comp / "verifiers", work / "verifiers"))
    chemistry = work / "chemistry"
    chemistry.mkdir()
    archive = work / "candidate.zip"
    with zipfile.ZipFile(dennis) as upstream, zipfile.ZipFile(archive, "w") as candidate:
        assert len(upstream.namelist()) == len(set(upstream.namelist())) == 18
        for member in upstream.infolist():
            raw = coefficients if member.filename == factor else upstream.read(member)
            candidate.writestr(member, raw)
            if member.filename.startswith("dfthcsos/"):
                (chemistry / Path(member.filename).name).write_bytes(raw)
    env = dict(os.environ, PYTHONPATH=f"{comp/'kickmix'}:{verifier}", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    receipts = []
    for salt in ["chemistry-refit-comparison", "chemistry-crossover-holdout"]:
        run = subprocess.run([sys.executable, str(verifier/"dfthcsos"/"verify.py"), str(chemistry), "--salt", salt], env=env, cwd=verifier, capture_output=True, text=True, check=True)
        receipt = json.loads(run.stdout[run.stdout.index("{"):])
        assert receipt["status"] == "PASS" and abs(receipt["score"] - 244258684.73075) < 0.02
        assert (receipt["toffoli_count"], receipt["num_qubits"]) == (12870, 405)
        receipts.append({"salt": salt, "result": receipt})
    shutil.copyfile(archive, out/"submission.zip")

cost = receipts[-1]["result"]["score"]
(out/"crossover-verification.json").write_text(json.dumps({
    "starting_archive": "dennis6886 V74", "coefficient_table": "goodpjw2008 V7",
    "submission_sha256": hashlib.sha256((out/"submission.zip").read_bytes()).hexdigest(),
    "receipts": receipts}, indent=2))
fig, ax = plt.subplots(figsize=(8, 2.4), layout="constrained")
labels = ["Dennis V74 with original weights", "Same gates with goodpjw2008 V7 weights"]
savings = [0, 244258787.432499-cost]
ax.barh(labels, savings, color=["#466784", "#008579"])
ax.set_xlim(0, 130)
for i, value in enumerate(savings):
    ax.text(value+2, i, f"{value:,.2f}", va="center")
ax.set_xlabel("Chemistry cost saved relative to V59")
ax.set_title("One coefficient file accounts for the full measured saving", loc="left")
plt.show()
print(f"Verified chemistry cost {cost:,.5f} with 12,870 Toffolis and 405 qubits.")


# %%

import io
# Check the scored V8 release and export its exact ZIP.
expected = {
    "invsqrt.kmb": "19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1",
    "dqi.kmb": "0af13d330e757dbf0acf8f1fd1a44a04483191877a1f359dff1463cb06e84c44",
    "dfthcsos/angle_k_0.kmb": "f5edd89038c4a6a7871c1fe86ff33242e147ad1b2a840758e503f27c6c7de7ea",
    "dfthcsos/angle_k_1.kmb": "0022d6b17fa7d8d0189194926e2d602ae2a14f4ce13fe41086969822d878b0b5",
    "dfthcsos/angle_k_2.kmb": "e6b62ad9444b7f0a16e2e76d1f79961ed1b8a78ab8c4ff5fc85902bffa5e3107",
    "dfthcsos/angle_k_3.kmb": "6621eac21cddfff6b4e86e788a9e8feef1c59b2760df5e3a7b14a4f5aa3f10c1",
    "dfthcsos/angle_k_4.kmb": "15a2330bf1c0cc04a708c3f01c909ff63eb5841fed7e73b83d59163052b155a2",
    "dfthcsos/angle_k_5.kmb": "7807ab5702bc1f41444e355cebcd41abf7a28ac7f5ae3d1213775f5b2ccb2373",
    "dfthcsos/angle_k_6.kmb": "29bf1b51036385e7d99ed81113912c29630f2aff7c8afeefec4fdf1a93f5ed9a",
    "dfthcsos/angle_k_7.kmb": "b7724a543b5c462f8287d6fa9e1ec2e77ddd0806ef341aaeb15bb1b556e3a4cf",
    "dfthcsos/angle_k_8.kmb": "7d534d5933291ba6d32cc2972b9f50f45d8b6b590f6ee0498781b9879812a03b",
    "dfthcsos/angle_k_9.kmb": "9d40a82c915fffaefa8ea27ec80958451f560897d5f9a389d5da268add4ce176",
    "dfthcsos/angle_k_10.kmb": "4ad6d88632e14af9146c3e895b52f54646a4b89c02567b4a5e1e26dd4ca0e4a2",
    "dfthcsos/angle_k_11.kmb": "f4c95d1e12579ebdb119443da1ee36926d0018529904300965176cd47302d38d",
    "dfthcsos/angle_k_12.kmb": "21c479b4f8dbd4cd1fac4c8bc67b1b600207e06eefe6947eef06b76bd1b7445e",
    "dfthcsos/angle_k_13.kmb": "88502ccdbb2195003a6440a5f906e8293270a0875954212d7469362086060e15",
    "dfthcsos/angle_k_14.kmb": "0c795ad2435783b5279f2bbc912b6a6b58358a8067d9738f11fed8b6ad8866c4",
    "dfthcsos/submission.npz": "738527f3287ca96d8083c56514931e71eed9496be7dadbdc3b400f6dbb3ca137"
}
source_v8 = parent
output_zip = out / "submission.zip"
with zipfile.ZipFile(source_v8) as scored, zipfile.ZipFile(output_zip) as crossover:
    assert len(scored.namelist()) == 18 and set(scored.namelist()) == set(expected)
    for name, digest in expected.items():
        with scored.open(name) as member:
            assert hashlib.file_digest(member, "sha256").hexdigest() == digest, name
        if name.startswith("dfthcsos/"):
            assert scored.read(name) == crossover.read(name), name
    with np.load(io.BytesIO(scored.read(factor)), allow_pickle=False) as values:
        assert set(values.files) == {"U", "W", "H2_I", "H1_I", "Hsym_lower", "tree_edges", "angle_words"}
        assert all(np.isfinite(values[key]).all() for key in values.files)
        assert values["angle_words"].dtype.kind in "iu" and np.all((values["angle_words"] >= 0) & (values["angle_words"] < 128))
        assert values["tree_edges"].dtype.kind in "iu" and np.all((values["tree_edges"] >= 0) & (values["tree_edges"] < 76))
source_hash = sha256(source_v8)
shutil.copyfile(source_v8, output_zip)
assert sha256(output_zip) == source_hash
(out / "v8-verification.json").write_text(json.dumps({"source_run": 378993603, "source_public_score": 33.62521, "zip_sha256": source_hash, "member_hashes": expected, "official_chemistry": receipts}, indent=2))
print("VERIFIED_SOURCE_V8", source_hash, output_zip.stat().st_size, cost, flush=True)


# %%

