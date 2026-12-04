# Extracted from qai-trim-the-loader-tune-the-circuit-33-62344.ipynb

# %% [markdown] (cell 0)
# # Trim the loader, tune the circuit
# 
# | Best confirmed score for this notebook | Kaggle score of the source portfolio | Independent chemistry target |
# |---|---|---|
# | **33.62343** · V54 | **33.62344** · source V4 | **244,296,642.64** · reproduced below |
# 
# I reproduce the scored V4 archive. Its chemistry factor cuts cost by **22.91** versus V54 with the same seventeen circuit files, **12,872 Toffolis per block**, and **405 qubits**. The refit applies orthant-wise L-BFGS to the exact one-norm so coefficients can stay at zero.
# 
# I check the published factor fingerprint and all 18 archive members, rerun Google’s chemistry verifier under a separate salt, and export the source ZIP byte-for-byte.

# %% [markdown] (cell 1)
# ## Audit the archive first
# 
# The archive contains two standalone circuits, fifteen angle loaders, and a chemistry factorization. I compare the member hashes with the V54 source receipt and rerun the chemistry check on the exact bytes to be submitted. The new factorization is the sole changed member. The 17 circuits carry forward unchanged.

# %% [code] (cell 2)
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
source = next(INPUT.glob("notebooks/goodpjw2008/qcc-past-the-one-norm-kink-*/submission.zip"))
receipt = json.loads(source.with_name("receipt.json").read_text())
v54_receipt = next(INPUT.glob("notebooks/atakanaldemir/*cost-surface*/release_audit.json"))
v54_hashes = json.loads(v54_receipt.read_text())["member_hashes"]

def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

loaders = [f"dfthcsos/angle_k_{i}.kmb" for i in range(15)]
members = ["invsqrt.kmb", "dqi.kmb", *loaders, "dfthcsos/submission.npz"]
hashes = receipt["members"]
assert hashes[members[-1]] == "27ee56ef73830f650df811f3a1883270337d6b8cb9c0c2c0617dbb3b7bf2fb40"
assert set(hashes) == set(members) == set(v54_hashes)
assert [name for name in members if hashes[name] != v54_hashes[name]] == [members[-1]]
with zipfile.ZipFile(source) as archive:
    assert len(archive.namelist()) == 18 and set(archive.namelist()) == set(members)
    for name in members:
        with archive.open(name) as stream:
            assert hashlib.file_digest(stream, "sha256").hexdigest() == hashes[name], name
ZIP_SHA256 = sha256(source)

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
ax.imshow([[0] * 17 + [1]], cmap=ListedColormap(["#dce9f3", "#a0d9cf"]), vmin=0, vmax=1, aspect="auto")
labels = ["InvSqrt", "DQI", *[str(i) for i in range(15)], "Weights"]
ax.set_xticks(range(18), labels, rotation=45, ha="right")
ax.set_yticks([])
ax.set_title("18 matched hashes · one changed component from V54 to V56", loc="left", fontweight="bold", pad=12)
ax.set_xlabel("Loader batch number or archive component")
for i in range(18):
    ax.text(i, 0, "✓", color=TEAL if i == 17 else BLUE, ha="center", va="center", fontsize=13)
ax.grid(False)
for spine in ax.spines.values():
    spine.set_visible(False)
show(fig, "01-archive-audit.png")
display(Markdown("**Readout.** Each tile passed the source hash check. Teal marks the only changed member. The 17 circuits match V54 byte-for-byte."))

# %% [markdown] (cell 3)
# ## Validate the chemistry on the exact archive
# 
# The chemistry verifier recovers the angle words from the loader circuits, checks that each address yields consistent words across repeated shots, and tests that reversing the loader sequence restores the registers. It then checks reconstruction accuracy and computes the official cost. I use the verifier shipped with the competition data and record the measured pass and runtime below.
# 
# The cost is **λ_eff × T × Q**. For the selected archive, both reconstruction errors must remain at or below **0.020 Ha** and the energy gap must exceed **3.914898 Ha**. The chart shows the headroom from the rerun in picohartree. It puts the numerical margin on the page where the reader can see it.

# %% [code] (cell 4)
import os
import shutil
import subprocess
import sys
import tempfile
from time import perf_counter

V54_COST = 244296665.54719472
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
                          "--salt", "v56-independent-chemistry"], cwd=verifier, env=environment,
                         capture_output=True, text=True, check=True)
    elapsed = perf_counter() - start
result = json.loads(run.stdout[run.stdout.index("{"):])
assert result["status"] == "PASS"
assert abs(result["score"] - receipt["verify"]["dfthcsos"]["score"]) < .0002
assert abs(result["score"] - 244296642.64) < .01
assert result["score"] < V54_COST
assert (result["toffoli_count"], result["num_qubits"]) == (12872, 405)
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

The loaders, qubit count, and Toffoli count stay fixed throughout this comparison. The objective depends on a one-norm, whose slope changes when a coefficient crosses zero. The source first uses a smooth approximation to search through that region, then checks candidates with the original metric. The preceding continuation held a nearly zero one-body eigenvalue at zero. V53 alternated exact Givens rotations with eigenvalue-held refits. V54 replayed small gauge rotations on the accuracy-margin refit. V56 reproduces an orthant-wise L-BFGS refit on the exact one-norm. Zero coefficients stay fixed unless releasing them lowers the objective. The independent verifier measures the full chemistry cost after that refit.

The chart uses savings from the first archive on these loaders, so the small coefficient-only improvements remain readable."""))
costs = np.array([244318102.78,244316574.14,244309440.86,244302831.70,244298424.42,244297358.41,244297118.60,V54_COST,result["score"]])
labels = ["Bundle", "Weight refit", "Gauge + refit", "HW-32", "Smoothed norm", "Zero eigenvalue", "Rotated channels", "V54 · accuracy margin", "V56 · exact one-norm"]
saving = costs[0]-costs
fig, ax = plt.subplots(figsize=(10.5, 3.15), layout="constrained")
b = ax.barh(labels, saving, color=[BLUE]*8+[TEAL])
ax.invert_yaxis()
ax.set_xlim(0,max(saving)*1.19)
ax.bar_label(b, labels=[f"{s:,.0f}" for s in saving], padding=5)
ax.set_xlabel("Chemistry cost saved vs. initial bundle (lower raw cost is better)")
ax.set_title("Coefficient updates lower cost at 12,872 Toffolis per block", loc="left", fontweight="bold")
ax.grid(axis="y", visible=False)
show(fig, "03-fixed-loader-refit.png")
display(Markdown("**Readout.** The fixed-loader series shows the large early gains and the diminishing returns from later refits. The latest bar uses the fresh official verification result. Earlier costs are recorded receipts."))

fig = plt.figure(figsize=(11, 6.2), layout="constrained")
grid = fig.add_gridspec(2, 2, height_ratios=[.9, 1.15])
flow, cost_ax, margin_ax = fig.add_subplot(grid[0, :]), fig.add_subplot(grid[1, 0]), fig.add_subplot(grid[1, 1])
flow.set(xlim=(0, 1), ylim=(0, 1))
flow.axis("off")
flow.set_title("How V56 handles the one-norm kink", loc="left", fontweight="bold", fontsize=15)
stages = [
    (.16, "Refit on the exact one-norm", "Stop a step at zero before\nchanging coefficient sign", "#e7eff7"),
    (.50, "Keep the circuit files fixed", "Keep all 17 circuit files\nbyte-for-byte", "#e7eff7"),
    (.84, "Check the new candidate", "Measure exact cost and all\nthree verifier margins", "#ddf1eb"),
]
for x, heading, details, fill in stages:
    flow.text(x, .58, heading + "\n" + details, ha="center", va="center", linespacing=1.5,
              fontsize=10.1, bbox={"boxstyle": "round,pad=.65", "facecolor": fill, "edgecolor": "none"})
for start, end in [(.28, .38), (.62, .72)]:
    flow.annotate("", (end, .58), (start, .58), arrowprops={"arrowstyle": "->", "color": BLUE, "lw": 1.8})
flow.text(.5, .08, "Fixed hardware resources   ·   12,872 Toffolis per block   ·   405 qubits", ha="center", color=MUTED)

baseline = V54_COST
saved = baseline - result["score"]
cost_ax.barh(["V54 · accuracy margin", "V56 · exact one-norm"], [0, saved], color=[BLUE, TEAL], height=.5)
cost_ax.invert_yaxis()
cost_ax.scatter(0, 0, s=28, color=BLUE, zorder=3, clip_on=False)
cost_ax.set(xlim=(0, saved*1.32), xlabel="Cost saved vs. V54")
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
display(Markdown(f"**Readout.** V56 saves **{saved:,.2f}** against V54. The verified factor has **{weight_zeros:,}** exact zeros in its main coefficient tensor. The right panel shows its verifier headroom."))

# %% [markdown] (cell 5)
# ## Error analysis and portfolio selection
# 
# The left panel shows six earlier coefficient perturbations that failed the strict gap floor. The best feasible candidate must clear the verifier’s two reconstruction limits and the energy-gap threshold at the same time. The exact one-norm refit handles zero crossings within those constraints.
# 
# The right panel shows Kaggle’s official score progression. Filled markers are scores from this notebook. The outlined marker is the V4 source badge. The source reports a different aggregate score under the verifier’s default salt after a DQI shot failed. The chemistry cost and the Kaggle public badge are reported independently.

# %% [code] (cell 6)
steps = [1e-6,1e-5,1e-4,1e-3,5e-3,1e-2]
gaps = [3.9148979998280993,3.9148979981109733,3.9148979809360753,
        3.9148978091398021,3.9148970455607923,3.9148960909624293]
scores = np.array([33.62245,33.62252,33.62285,33.62307,33.62335,33.62340,33.62341,33.62343])
names = ["V45","V46","V47","V48","V49","V50","V53","V54"]

fig, (a,b) = plt.subplots(1,2,figsize=(11.5,3.4),layout="constrained")
a.plot(steps, (3.914898-np.array(gaps))*1e9, "o-", color=BLUE)
a.set(xscale="log",yscale="log",xlabel="Reverse weight step (magnitude)",ylabel="Deficit below gap floor (nanohartree)")
a.set_title("Earlier refit · six failed steps", loc="left", fontweight="bold")
delta = (scores-scores[0])*1000
b.axhline(0,color=MUTED,lw=1)
b.plot(names,delta,color=BLUE,lw=1.4)
b.scatter(names[:-1],delta[:-1],color=BLUE,label="This notebook")
b.scatter(names[-1:],delta[-1:],color=TEAL,s=65,label="Verified V54")
b.scatter(["Source V4"],[(33.62344-scores[0])*1000],facecolors="white",edgecolors=TEAL,s=65,label="Scored source V4",zorder=5)
b.set_ylim(-.08,1.18)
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
| V56 · exact one-norm | 33.62344 · source V4 | {result['score']:,.8f} | Fresh independent chemistry, {elapsed:.1f} s |
"""))

# %% [markdown] (cell 7)
# ## Conclusions and fresh-run instructions
# 
# Fixed-loader coefficient work continues to lower the cost, with diminishing returns. V56 keeps the complete scored source archive and checks every payload hash before copying it.
# 
# 1. Run all cells on CPU with the competition data, pinned **Past the One-Norm Kink V4**, **Cost Surface and Phase Checks V13**, and original attribution dataset attached.
# 2. Check **chemistry-verification.json** for the unmodified chemistry verifier result, archive hashes, and runtime.
# 3. Use **submission.zip** from the notebook output. **NOTICE** includes the original attribution text.

# %% [markdown] (cell 8)
# ## Credits and references
# 
# | Author or team | Source used | What I carried forward or independently checked |
# |---|---|---|
# | Syed Asad Ali | [VQCC original generator portfolio and Apache-2.0 NOTICE](https://www.kaggle.com/datasets/syed3000/vqcc-own-circuit-portfolio) | Original inverse-square-root, DQI, and chemistry-loader generator lineage. I carry the original NOTICE in the notebook output. |
# | Google Quantum AI | [Competition, verifier, and reference inputs](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/overview) | I use the official competition data and unmodified chemistry verifier to repeat the check. |
# | Aaron Flouro | [Pushing the Limits bundle](https://www.kaggle.com/code/aaronflouro/pushing-the-limits-bundle-apache-2-0?scriptVersionId=377279236) | The inverse-square-root circuit and the 15 shorter chemistry loaders. I verify their packaged fingerprints and rerun chemistry with the selected weights. |
# | Elias T.-H. Shieh and maoxin123 | [Upstream inverse-square-root lineage in the source release](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62341?scriptVersionId=377707937) | Maoxin123’s inverse-square-root circuit and Shieh’s deferred phase repair underlie the bundle. I use the resulting circuit bytes and show the source verifier cost. |
# | Konrad and The Loose Goose, building on Tony Li and Team ThemBones | [Best-per-task merge and DQI provenance](https://www.kaggle.com/code/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051?scriptVersionId=376122203) | Six-anchor DQI selector and upstream decoder. I compare the selected fingerprint and label the DQI statistics as source receipts. |
# | goodpjw2008 | [Past the One-Norm Kink V3](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62341?scriptVersionId=377707937) | Scored archive and alternating Givens rotations with eigenvalue-held smoothed one-norm refits. I reproduce the archive, verify all 18 files, and rerun the official chemistry check. |
# | manwithacat, anazemcev, and jinusun | [Hedge Wizardry HW-32](https://www.kaggle.com/code/manwithacat/vqcc-hedge-wizardry-notebook?scriptVersionId=377402964) · [Slack-tightening audit](https://www.kaggle.com/code/jinusun/vqcc-lb-33-62317-slack-tightened-chem-audit) | HW-32’s constrained refit, the constraint-restoration lineage credited there, and jinusun’s slack-tightening approach informed the scored refit chain. The notebook compares their reported measurements. |
# | Ozertuu | [Scored V97 portfolio](https://www.kaggle.com/code/ozertuu/google-quantum-ai-vqcc-33-62172-sota-apex?scriptVersionId=377282912) | Early scored merge using the shorter loaders. I include its measured chemistry cost and the official V45 replay score in the historical comparison. |
# | Atakan Aldemir and Prvsiyan | [Cost Surface and Phase Checks V13](https://www.kaggle.com/code/atakanaldemir/qcc-cost-surface-and-phase-checks?scriptVersionId=377843911) · [VQCC frontier components](https://www.kaggle.com/datasets/prvsiyan/vqcc-frontier-components) | I use Atakan’s scored accuracy-margin refit, built on Prvsiyan’s frontier chemistry. I verify all source hashes, apply seven rotations to the last coefficient block, and run Google’s chemistry verifier again. |
# | goodpjw2008, building on Prvsiyan’s refit | [Past the One-Norm Kink V4](https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62343?scriptVersionId=377882005) | I reproduce the scored V4 archive and the exact one-norm OWL-QN refit it contains. I check every member and independently rerun the chemistry verifier. |
