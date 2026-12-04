
# %% [markdown] (cell 0)
# # When Fewer Qubits Cost Less
# 
# The 36-qubit inverse-square-root circuit uses more Toffolis per shot than the 37-qubit
# version it replaces. It still costs less. In DQI, one failed test shot can wipe out
# that entire gain on the overall score. A quantum compiler has to trade qubits, gates
# and correctness against the actual metric. [36-qubit circuit and verification log](https://www.kaggle.com/code/maoxin123/qcc-33-328-36-qubit-invsqrt-at-60-566)
# 
# This notebook walks through that trade on three public circuits. You can run the score
# calculations and a small rotation example without downloading any circuits. The last
# section assembles the competition ZIP from pinned public files and shows how to verify it.

# %% [markdown] (cell 1)
# Version 1 scored **33.32790** on Kaggle (submission 59154568). This version keeps the
# same inverse-square-root and DQI circuits and uses Evgeny Dvorkin's public V91
# chemistry coefficients. The chemistry cost falls by about 0.465 and passes three
# local verifier salts. At fixed costs for the other two tasks, the expected score
# change is below the leaderboard's display precision. [V91 source and receipts](https://www.kaggle.com/code/evgendvorkin/google-quantum-ai-deep-eda-with-analogies)

# %% [markdown] (cell 2)
# ## What does the score reward?
# 
# For each task, divide the reference cost by the candidate cost. Take the cube root of
# the product of the three ratios. A 3% cut in one cost raises the overall score by about
# 1.02% when the other two costs stay fixed. [Official metric](https://www.kaggle.com/code/metric/google-quantum-ai-metric)
# 
# | Task | Quantity the verifier prices | Question for the compiler |
# | --- | --- | --- |
# | Inverse square root | Qubits × Toffoli-equivalent cost per shot | Can extra gates buy a qubit back? |
# | DQI | Qubits² × Toffolis per shot × repetition overhead | What is the cost of a rare wrong answer? |
# | Chemistry | Qubits × Toffolis × effective normalization | Which parts of the circuit pay for a shorter angle loader? |
# 
# Toffoli-equivalent cost includes the T gates needed to synthesize rotations. The DQI
# repetition term uses an upper confidence bound on failure. Chemistry counts qubits and
# Toffolis for the entire block encoding. [Official metric](https://www.kaggle.com/code/metric/google-quantum-ai-metric)

# %% [markdown] (cell 3)
# ## The price of one qubit
# 
# Compare maoxin123's published 37-qubit and 36-qubit circuits. To break even after removing
# one qubit, the 36-qubit circuit can spend up to 37/36 times as much per shot. The plot
# marks the measured circuit on that curve. [maoxin123's comparison](https://www.kaggle.com/code/maoxin123/qcc-33-328-36-qubit-invsqrt-at-60-566)

# %% [code] (cell 4)
import math

old_width, old_cost = 37, 60639.92586221679
new_width, new_cost = 36, 60566.49055755214
old_gate_cost = old_cost / old_width
new_gate_cost = new_cost / new_width

gate_change = 100 * (new_gate_cost / old_gate_cost - 1)
cost_change = 100 * (new_cost / old_cost - 1)
break_even = 100 * (old_width / new_width - 1)

print(f"Per-shot gate cost: {old_gate_cost:,.2f} → {new_gate_cost:,.2f} Toffoli equivalents")
print(f"Gate cost change: {gate_change:+.3f}% | Break-even allowance: +{break_even:.3f}%")
print(f"Task cost: {old_cost:,.2f} → {new_cost:,.2f} ({cost_change:+.3f}%)")

# %% [code] (cell 5)
import matplotlib.pyplot as plt

navy, orange = "#1f3a5f", "#D55E00"
style = {
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#9c9b91",
    "axes.labelcolor": navy,
    "grid.color": "#e1e0d9",
    "xtick.color": "#555650",
    "ytick.color": "#555650",
    "pdf.fonttype": 42,
}
with plt.rc_context(style):
    fig, ax = plt.subplots(figsize=(7.2, 4.0), layout="constrained")
    extra = [i / 20 for i in range(91)]
    changed = [100 * (new_width / old_width * (1 + x / 100) - 1) for x in extra]
    ax.plot(extra, extra, color="#73756f", linestyle="--", linewidth=1.3)
    ax.plot(extra, changed, color=navy, linewidth=2.0)
    ax.axhline(0, color="#9c9b91", linewidth=1.0)
    ax.scatter(gate_change, cost_change, color=orange, edgecolor="white",
               linewidth=0.8, s=75, zorder=4)
    ax.annotate("Published 36-qubit circuit", (gate_change, cost_change),
                xytext=(2.95, -1.25), color=navy,
                arrowprops={"arrowstyle": "-", "color": "#73756f"})
    ax.scatter(break_even, 0, s=43, facecolors="white", edgecolors=navy, zorder=3)
    ax.annotate("Break-even point", (break_even, 0), xytext=(3.02, 1.54),
                color=navy, arrowprops={"arrowstyle": "-", "color": "#73756f"})
    ax.text(3.4, 4.18, "37 qubits", color="#555650")
    ax.text(0.55, -2.45, "36 qubits", color=navy)
    ax.set(xlim=(0, 4.5), ylim=(-3.2, 4.6),
           xlabel="Increase in gate cost per shot (%)",
           ylabel="Change in inverse-square-root cost (%)")
    ax.set_title("One fewer qubit buys room for more gates", loc="left",
                 fontweight="bold", color=navy, pad=12)
    ax.grid(axis="y")
    ax.set_axisbelow(True)
    if "FIGURE_OUTPUT" in globals():
        fig.savefig(FIGURE_OUTPUT, bbox_inches="tight")
    plt.show()

# %% [markdown] (cell 6)
# **Figure 1.** Both lines are exact cost calculations relative to the published 37-qubit
# circuit. The filled marker uses the published default-salt gate cost for the 36-qubit
# circuit. The open marker shows the break-even budget. The actual circuit lands 0.12%
# below the measured cost of the 37-qubit design.

# %% [markdown] (cell 7)
# ## What does one DQI error cost?
# 
# The Loose Goose's six-anchor circuit uses the same 900-qubit decoder family with a
# lighter selector. The author measured about three fewer Toffolis per shot than the
# three-anchor version using paired test inputs. One rare value error can matter much
# more. The verifier uses a one-sided binomial confidence bound even when zero errors
# are observed. [DQI method and paired comparison](https://www.kaggle.com/code/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051)
# 
# The cell below holds the six-anchor circuit's width and per-shot gate count fixed.
# It changes only the number of failed shots from zero to one, using the official
# 102,400-shot test and its confidence parameter. [Official metric](https://www.kaggle.com/code/metric/google-quantum-ai-metric)

# %% [code] (cell 8)
shots = 102_400
log_delta = -128 * math.log(2)
fixed_gate_count = 316_111.1348046875
fixed_width = 900


def error_bound(errors):
    if errors not in (0, 1):
        raise ValueError("This worked example covers zero or one failed shot.")
    if errors == 0:
        return -math.expm1(log_delta / shots)
    low, high = 0.0, 0.0625
    for _ in range(64):
        p = (low + high) / 2
        log_probability = shots * math.log1p(-p) + math.log1p(shots * p / (1 - p))
        if log_probability > log_delta:
            low = p
        else:
            high = p
    return high


def repetition_overhead(errors):
    p = error_bound(errors)
    return math.log(2) / -math.log(0.5 + 2 * math.sqrt(p))


dqi_scenarios = []
for errors in (0, 1):
    overhead = repetition_overhead(errors)
    cost = fixed_width**2 * fixed_gate_count * overhead
    dqi_scenarios.append(cost)
    print(f"{errors} failed shots | repetition {overhead:.6f} | DQI cost {cost:,.0f}")

penalty = dqi_scenarios[1] / dqi_scenarios[0]
print(f"DQI cost increase: {100 * (penalty - 1):.3f}%")
print(f"Overall score change with other tasks fixed: {100 * (penalty**(-1/3) - 1):+.3f}%")

# %% [markdown] (cell 9)
# A zero-error run gives evidence about a particular test draw. Independent local salts
# show how much the same file's measured cost can move. Kaggle uses a separate salt for
# each leaderboard split. [Official metric](https://www.kaggle.com/code/metric/google-quantum-ai-metric)
# 
# ## Chemistry has a loader budget
# 
# An angle loader writes the rotation words for one batch. The circuit applies those
# rotations and eventually undoes the loader. goodpjw2008's public comparison cuts a
# pass from 3,357 to 3,304 Toffolis. The block encoding uses two loader passes and
# 6,500 other Toffolis. That makes 53 fewer Toffolis per pass worth 106 in the full
# circuit. [Public shorter-loader comparison](https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-32786)
# 
# Some rotation words have freedom. In a tree that rotates from a parent into a fresh
# child, a zero-amplitude parent and child stay zero at any angle. This gives the compiler
# choices about what to load at that address. A change can affect the loader that writes
# the batch and the next loader that removes it. Treat the whole loader family and its
# factorization as one unit. [Public loader construction](https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-32786)

# %% [code] (cell 10)
def rotate(state, parent, child, angle):
    out = list(state)
    a, b = state[parent], state[child]
    out[parent] = math.cos(angle) * a - math.sin(angle) * b
    out[child] = math.sin(angle) * a + math.cos(angle) * b
    return tuple(out)


def decode_tree(first_angle, second_angle):
    state = rotate((1.0, 0.0, 0.0), 0, 1, first_angle)
    return rotate(state, 1, 2, second_angle)


dead_a, dead_b = (decode_tree(0, angle) for angle in (0, math.pi / 4))
live_a, live_b = (decode_tree(math.pi / 4, angle) for angle in (0, math.pi / 4))
assert dead_a == dead_b
assert not all(math.isclose(a, b, abs_tol=1e-12) for a, b in zip(live_a, live_b))
print("Zero-amplitude branch:", dead_a, "for both angles")
print("Live branch:", tuple(round(x, 3) for x in live_a), "→", tuple(round(x, 3) for x in live_b))

previous_word, next_word = 0b101, 0b011
for middle_word in (0b000, previous_word, next_word):
    into_batch = previous_word ^ middle_word
    out_of_batch = middle_word ^ next_word
    assert previous_word ^ into_batch ^ out_of_batch == next_word
    print(f"Middle word {middle_word:03b}: load delta {into_batch:03b}, next delta {out_of_batch:03b}")

before, after = (2 * loader_pass + 6500 for loader_pass in (3357, 3304))
print(f"Block encoding Toffolis: {before:,} → {after:,}")
print(f"Score gain at fixed normalization and width: {100 * ((before / after)**(1/3) - 1):.3f}%")

# %% [markdown] (cell 11)
# ## Put the gains on one scale
# 
# The three changes affect different costs, so their score multipliers multiply.
# The example below starts at an index of 100. It uses the measured inverse-square-root
# costs, the author's paired DQI gate difference at fixed error overhead and the chemistry
# Toffoli change at fixed width and normalization. The last row adds one DQI failure.
# This is a worked comparison of isolated effects. The verified package below has its own
# costs and score. [Inverse square root](https://www.kaggle.com/code/maoxin123/qcc-33-328-36-qubit-invsqrt-at-60-566) · [Paired DQI comparison](https://www.kaggle.com/code/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051) · [Chemistry loader counts](https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-32786)

# %% [code] (cell 12)
effects = (
    ("Use 36 qubits for inverse square root", new_cost / old_cost),
    ("Change the DQI selector", fixed_gate_count / (fixed_gate_count + 3.07)),
    ("Shorten the chemistry loaders", after / before),
    ("Then observe one failed DQI shot", penalty),
)
index = 100.0
for label, cost_ratio in effects:
    multiplier = cost_ratio**(-1/3)
    index *= multiplier
    print(f"{label:42s} {100 * (multiplier - 1):+.4f}%  |  score index {index:.4f}")

# %% [markdown] (cell 13)
# ## Assemble three public circuits
# 
# | Task | Circuit | Primary credit |
# | --- | --- | --- |
# | Inverse square root | 36-qubit circuit (c52e0b94) | maoxin123 |
# | DQI | Six-anchor selector (3fb3bafb) | The Loose Goose |
# | Chemistry | Original 15 loaders and V91 coefficients (ebad3710) | goodpjw2008 and Evgeny Dvorkin |
# 
# The next cell copies the published V91 archive byte for byte after checking its
# SHA-256 and all 18 member digests. The loader family and the refitted coefficients
# stay together inside the archive. [Public V91 archive](https://www.kaggle.com/code/evgendvorkin/google-quantum-ai-deep-eda-with-analogies)

# %% [markdown] (cell 14)
# ### Run the assembly
# 
# On Kaggle, attach version 91 of **Google Quantum AI | Deep EDA with Analogies** as a
# Notebook Output. Running this notebook writes **submission.zip**, the member
# digests, the licence and the notice to **/kaggle/working**.
# 
# Locally, save the original V91 **submission.zip** as **inputs/v91-submission.zip**.
# Set **BUILD_SUBMISSION** to **True** to verify it and copy it to **build/**.
# 
# - Verify the output with the official verifiers supplied with the competition. Use the
#   Linux Python 3.13 runtime for the supplied kickmix binary, put the competition's
#   **kickmix** and **verifiers** folders on **PYTHONPATH**, then run the commands below.
#   Set **PUBLIC_DATA** to the competition data directory and **CIRCUITS** to the unpacked ZIP.
# 
# ~~~bash
# export PYTHONPATH="$PUBLIC_DATA/kickmix:$PUBLIC_DATA/verifiers"
# python3.13 "$PUBLIC_DATA/verifiers/invsqrt/verify_submission_invsqrt.py" "$CIRCUITS/invsqrt.kmb"
# python3.13 "$PUBLIC_DATA/verifiers/dqi/verify_submission_dqi.py" "$CIRCUITS/dqi.kmb"
# python3.13 "$PUBLIC_DATA/verifiers/dfthcsos/verify.py" "$CIRCUITS/dfthcsos"
# ~~~

# %% [code] (cell 15)
ARCHIVE_SHA256 = '9ac7b7c8a45eab35bd8f7dd58357de542d786d2cc9d9b21bc98c4023d124b7ec'
PINS = {
    "dfthcsos/angle_k_0.kmb": "f2004c1f1d12f4a0028252aa3febd713856d246ff21134ca91a92348c4bf2994",
    "dfthcsos/angle_k_1.kmb": "58a6872daeae102b530d617fbbebfcec01ab9de7ec75247eb9e301e707c940c3",
    "dfthcsos/angle_k_10.kmb": "e779ca18acaf2c7e00853d2957f3d8284d6f89ecf4a38b8f0e0740a1d1a5d56a",
    "dfthcsos/angle_k_11.kmb": "a3e64e5547c79c48e11b26757a2361cff4a05c23a491bcbd6a5aa8bc2582f2ae",
    "dfthcsos/angle_k_12.kmb": "edf8ba4028da728179528ddac5c84823d223f7304069fdad6c07a8eef9138061",
    "dfthcsos/angle_k_13.kmb": "7d66ccb79fae746629c432ba4de9bd54161ac68019f26717c2223cde97525aa9",
    "dfthcsos/angle_k_14.kmb": "a3310559e88ed16e7a88fc7241b35342276b9603731d7ed2694034f58729b301",
    "dfthcsos/angle_k_2.kmb": "29904affa1722a771ef2e8aa79c1942549c4457dbf8856d94c7103a518f66619",
    "dfthcsos/angle_k_3.kmb": "2bb6f847a117ee67f8c5b279a8d2200283848d1aaf3a90710c4f53546303caca",
    "dfthcsos/angle_k_4.kmb": "f1f4d4fed75c6f693b4b35fd7b61215342adfacccc701a9aa50bf3ce610c5034",
    "dfthcsos/angle_k_5.kmb": "2792c29547b3e7930a43b11bb0e51fc13b7ed1e4dcfddbf8e387a8de788f6873",
    "dfthcsos/angle_k_6.kmb": "f6b73d41c2e9b5138d53534861d26dbb83d9f3cb6d1781f112f7bc419b0f5109",
    "dfthcsos/angle_k_7.kmb": "fccbd626570dbce081d62032b98d0b3bef2a860e803fa4ce9e7530f1c3cacd71",
    "dfthcsos/angle_k_8.kmb": "d9b184e454b7e80dde499de5f526a6505819cc819bc1cc2fdc3c6f2813287595",
    "dfthcsos/angle_k_9.kmb": "c19dcdeb1284cb00fa7b3f38efd8ff87d1f1f4ecbc03f688c98740221d8ff7fe",
    "dfthcsos/submission.npz": "ebad371037aba2ff68f2e3fecd5319feb4ae8e3cb1b379685c46bf6fdb5c2961",
    "dqi.kmb": "3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f",
    "invsqrt.kmb": "c52e0b946cdd58bff7453e7b5db64c81f59cf7d7f0595263b309f575ef361bbc"
}
NOTICE = 'VCC public circuit tutorial\n\nSyed Asad Ali built the original inverse-square-root, DQI and chemistry compiler lines.\n\nInverse square root. The 36-qubit circuit is maoxin123\'s. It follows Team ThemBones (Danish Ali),\nRithvik Redrouthu, varianceofx and evgendvorkin\'s public work.\nhttps://www.kaggle.com/code/maoxin123/qcc-33-328-36-qubit-invsqrt-at-60-566\n\nDQI. The six-anchor selector is from The Loose Goose (konradbhopenottaken). The decoder lineage\nincludes Tony Li (Entangled Team), Team ThemBones, Atakan Aldemir, Agniv Banerjee (SomeJoint)\nand James Day (jday96314), with public rewrites by goodpjw2008, evgendvorkin and ozertuu.\nhttps://www.kaggle.com/code/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051\nhttps://www.kaggle.com/datasets/konradbhopenottaken/qcc-light-mu-selector-dqi\n\nChemistry. goodpjw2008 made the selected loader family and weight refit from maoxin123’s public table and loaders and Atakan Aldemir’s refit. Earlier work includes Team ThemBones (Danish Ali), Almond Labs, Lera (marculera), No Bodies (rupam2020), Rithvik Redrouthu, boristown, prvsiyan, Leo Tang, zhuangbility, evgendvorkin and ozertuu.\nhttps://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-32786\nhttps://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-3279\n\nGoogle Quantum AI provides the task specifications, kickmix, the official metric and the verifiers.\nThe public circuit artifacts are used under the Apache License, Version 2.0.\n\nUpstream NOTICE (from the public DQI dataset)\n\nVQCC own-circuit portfolio\nCopyright 2026 Syed Asad Ali. Licensed under the Apache License, Version 2.0.\n\nCredits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,\nFable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.\n\nLineage notice (Apache-2.0, Section 4(d): this NOTICE must be carried by every redistribution):\n- The inverse-square-root generator, the DQI decoder generator (v12 and later), the chemistry\n  loader compiler, and all circuits built from them are the original work of Syed Asad Ali\n  (Kaggle: syed3000; dataset syed3000/vqcc-own-circuit-portfolio).\n- Any redistribution of these files, or of works derived from them at any number of steps\n  removed (a fork of a fork of a fork, however many levels down), must include this NOTICE (or\n  its full attribution text) in a readable place, and must name "Syed Asad Ali" as the original\n  builder in its credit or lineage line, before any later contributors.\n- Improvements by others are welcome; please credit them after the original builder.\n\nV91 chemistry coefficients were refitted by Evgeny Dvorkin. The three archived circuits retain their upstream credits and Apache 2.0 terms.\nhttps://www.kaggle.com/code/evgendvorkin/google-quantum-ai-deep-eda-with-analogies\n'
LICENSE = '\n                                 Apache License\n                           Version 2.0, January 2004\n                        http://www.apache.org/licenses/\n\n   TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION\n\n   1. Definitions.\n\n      "License" shall mean the terms and conditions for use, reproduction,\n      and distribution as defined by Sections 1 through 9 of this document.\n\n      "Licensor" shall mean the copyright owner or entity authorized by\n      the copyright owner that is granting the License.\n\n      "Legal Entity" shall mean the union of the acting entity and all\n      other entities that control, are controlled by, or are under common\n      control with that entity. For the purposes of this definition,\n      "control" means (i) the power, direct or indirect, to cause the\n      direction or management of such entity, whether by contract or\n      otherwise, or (ii) ownership of fifty percent (50%) or more of the\n      outstanding shares, or (iii) beneficial ownership of such entity.\n\n      "You" (or "Your") shall mean an individual or Legal Entity\n      exercising permissions granted by this License.\n\n      "Source" form shall mean the preferred form for making modifications,\n      including but not limited to software source code, documentation\n      source, and configuration files.\n\n      "Object" form shall mean any form resulting from mechanical\n      transformation or translation of a Source form, including but\n      not limited to compiled object code, generated documentation,\n      and conversions to other media types.\n\n      "Work" shall mean the work of authorship, whether in Source or\n      Object form, made available under the License, as indicated by a\n      copyright notice that is included in or attached to the work\n      (an example is provided in the Appendix below).\n\n      "Derivative Works" shall mean any work, whether in Source or Object\n      form, that is based on (or derived from) the Work and for which the\n      editorial revisions, annotations, elaborations, or other modifications\n      represent, as a whole, an original work of authorship. For the purposes\n      of this License, Derivative Works shall not include works that remain\n      separable from, or merely link (or bind by name) to the interfaces of,\n      the Work and Derivative Works thereof.\n\n      "Contribution" shall mean any work of authorship, including\n      the original version of the Work and any modifications or additions\n      to that Work or Derivative Works thereof, that is intentionally\n      submitted to Licensor for inclusion in the Work by the copyright owner\n      or by an individual or Legal Entity authorized to submit on behalf of\n      the copyright owner. For the purposes of this definition, "submitted"\n      means any form of electronic, verbal, or written communication sent\n      to the Licensor or its representatives, including but not limited to\n      communication on electronic mailing lists, source code control systems,\n      and issue tracking systems that are managed by, or on behalf of, the\n      Licensor for the purpose of discussing and improving the Work, but\n      excluding communication that is conspicuously marked or otherwise\n      designated in writing by the copyright owner as "Not a Contribution."\n\n      "Contributor" shall mean Licensor and any individual or Legal Entity\n      on behalf of whom a Contribution has been received by Licensor and\n      subsequently incorporated within the Work.\n\n   2. Grant of Copyright License. Subject to the terms and conditions of\n      this License, each Contributor hereby grants to You a perpetual,\n      worldwide, non-exclusive, no-charge, royalty-free, irrevocable\n      copyright license to reproduce, prepare Derivative Works of,\n      publicly display, publicly perform, sublicense, and distribute the\n      Work and such Derivative Works in Source or Object form.\n\n   3. Grant of Patent License. Subject to the terms and conditions of\n      this License, each Contributor hereby grants to You a perpetual,\n      worldwide, non-exclusive, no-charge, royalty-free, irrevocable\n      (except as stated in this section) patent license to make, have made,\n      use, offer to sell, sell, import, and otherwise transfer the Work,\n      where such license applies only to those patent claims licensable\n      by such Contributor that are necessarily infringed by their\n      Contribution(s) alone or by combination of their Contribution(s)\n      with the Work to which such Contribution(s) was submitted. If You\n      institute patent litigation against any entity (including a\n      cross-claim or counterclaim in a lawsuit) alleging that the Work\n      or a Contribution incorporated within the Work constitutes direct\n      or contributory patent infringement, then any patent licenses\n      granted to You under this License for that Work shall terminate\n      as of the date such litigation is filed.\n\n   4. Redistribution. You may reproduce and distribute copies of the\n      Work or Derivative Works thereof in any medium, with or without\n      modifications, and in Source or Object form, provided that You\n      meet the following conditions:\n\n      (a) You must give any other recipients of the Work or\n          Derivative Works a copy of this License; and\n\n      (b) You must cause any modified files to carry prominent notices\n          stating that You changed the files; and\n\n      (c) You must retain, in the Source form of any Derivative Works\n          that You distribute, all copyright, patent, trademark, and\n          attribution notices from the Source form of the Work,\n          excluding those notices that do not pertain to any part of\n          the Derivative Works; and\n\n      (d) If the Work includes a "NOTICE" text file as part of its\n          distribution, then any Derivative Works that You distribute must\n          include a readable copy of the attribution notices contained\n          within such NOTICE file, excluding those notices that do not\n          pertain to any part of the Derivative Works, in at least one\n          of the following places: within a NOTICE text file distributed\n          as part of the Derivative Works; within the Source form or\n          documentation, if provided along with the Derivative Works; or,\n          within a display generated by the Derivative Works, if and\n          wherever such third-party notices normally appear. The contents\n          of the NOTICE file are for informational purposes only and\n          do not modify the License. You may add Your own attribution\n          notices within Derivative Works that You distribute, alongside\n          or as an addendum to the NOTICE text from the Work, provided\n          that such additional attribution notices cannot be construed\n          as modifying the License.\n\n      You may add Your own copyright statement to Your modifications and\n      may provide additional or different license terms and conditions\n      for use, reproduction, or distribution of Your modifications, or\n      for any such Derivative Works as a whole, provided Your use,\n      reproduction, and distribution of the Work otherwise complies with\n      the conditions stated in this License.\n\n   5. Submission of Contributions. Unless You explicitly state otherwise,\n      any Contribution intentionally submitted for inclusion in the Work\n      by You to the Licensor shall be under the terms and conditions of\n      this License, without any additional terms or conditions.\n      Notwithstanding the above, nothing herein shall supersede or modify\n      the terms of any separate license agreement you may have executed\n      with Licensor regarding such Contributions.\n\n   6. Trademarks. This License does not grant permission to use the trade\n      names, trademarks, service marks, or product names of the Licensor,\n      except as required for reasonable and customary use in describing the\n      origin of the Work and reproducing the content of the NOTICE file.\n\n   7. Disclaimer of Warranty. Unless required by applicable law or\n      agreed to in writing, Licensor provides the Work (and each\n      Contributor provides its Contributions) on an "AS IS" BASIS,\n      WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or\n      implied, including, without limitation, any warranties or conditions\n      of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or FITNESS FOR A\n      PARTICULAR PURPOSE. You are solely responsible for determining the\n      appropriateness of using or redistributing the Work and assume any\n      risks associated with Your exercise of permissions under this License.\n\n   8. Limitation of Liability. In no event and under no legal theory,\n      whether in tort (including negligence), contract, or otherwise,\n      unless required by applicable law (such as deliberate and grossly\n      negligent acts) or agreed to in writing, shall any Contributor be\n      liable to You for damages, including any direct, indirect, special,\n      incidental, or consequential damages of any character arising as a\n      result of this License or out of the use or inability to use the\n      Work (including but not limited to damages for loss of goodwill,\n      work stoppage, computer failure or malfunction, or any and all\n      other commercial damages or losses), even if such Contributor\n      has been advised of the possibility of such damages.\n\n   9. Accepting Warranty or Additional Liability. While redistributing\n      the Work or Derivative Works thereof, You may choose to offer,\n      and charge a fee for, acceptance of support, warranty, indemnity,\n      or other liability obligations and/or rights consistent with this\n      License. However, in accepting such obligations, You may act only\n      on Your own behalf and on Your sole responsibility, not on behalf\n      of any other Contributor, and only if You agree to indemnify,\n      defend, and hold each Contributor harmless for any liability\n      incurred by, or claims asserted against, such Contributor by reason\n      of your accepting any such warranty or additional liability.\n\n   END OF TERMS AND CONDITIONS\n\n   APPENDIX: How to apply the Apache License to your work.\n\n      To apply the Apache License to your work, attach the following\n      boilerplate notice, with the fields enclosed by brackets "[]"\n      replaced with your own identifying information. (Don\'t include\n      the brackets!)  The text should be enclosed in the appropriate\n      comment syntax for the file format. We also recommend that a\n      file or class name and description of purpose be included on the\n      same "printed page" as the copyright notice for easier\n      identification within third-party archives.\n\n   Copyright [yyyy] [name of copyright owner]\n\n   Licensed under the Apache License, Version 2.0 (the "License");\n   you may not use this file except in compliance with the License.\n   You may obtain a copy of the License at\n\n       http://www.apache.org/licenses/LICENSE-2.0\n\n   Unless required by applicable law or agreed to in writing, software\n   distributed under the License is distributed on an "AS IS" BASIS,\n   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.\n   See the License for the specific language governing permissions and\n   limitations under the License.\n'

from hashlib import file_digest
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import os


def sha256(path):
    with path.open("rb") as artifact:
        return file_digest(artifact, "sha256").hexdigest()


def find_public_archive(kaggle_input):
    for candidate in sorted(kaggle_input.rglob("submission.zip")):
        if sha256(candidate) == ARCHIVE_SHA256:
            return candidate
    raise FileNotFoundError("Attach the verified submission.zip from notebook version 91.")


def build_submission(source_path, output_dir):
    if sha256(source_path) != ARCHIVE_SHA256:
        raise ValueError("The public archive does not match the V91 SHA-256 pin.")
    with ZipFile(source_path) as archive:
        entries = archive.namelist()
        if len(entries) != len(PINS) or set(entries) != set(PINS):
            raise ValueError("Unexpected competition ZIP members.")
        for name, expected in PINS.items():
            with archive.open(name) as entry:
                if file_digest(entry, "sha256").hexdigest() != expected:
                    raise ValueError(f"Unexpected SHA-256 for {name}")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "submission.zip"
    with TemporaryDirectory(dir=output_dir) as temp:
        candidate = Path(temp) / "submission.zip"
        copyfile(source_path, candidate)
        if sha256(candidate) != ARCHIVE_SHA256:
            raise ValueError("The copied archive does not match the V91 SHA-256 pin.")
        os.replace(candidate, output_path)
    (output_dir / "NOTICE.txt").write_text(NOTICE, encoding="utf-8")
    (output_dir / "LICENSE.txt").write_text(LICENSE, encoding="utf-8")
    (output_dir / "sha256-members.json").write_text(json.dumps(PINS, indent=2) + "\n", encoding="utf-8")
    print(f"{output_path.name} | {len(PINS)} files | SHA-256 {ARCHIVE_SHA256}")
    return output_path


kaggle_input = Path("/kaggle/input")
BUILD_SUBMISSION = kaggle_input.is_dir()
if BUILD_SUBMISSION:
    path = find_public_archive(kaggle_input) if kaggle_input.is_dir() else Path("inputs/v91-submission.zip")
    working = Path("/kaggle/working") if kaggle_input.is_dir() else Path("build")
    build_submission(path, working)

# %% [markdown] (cell 16)
# ### Read the verifier receipts
# 
# The following cell shows local checks of these exact public files. The default-salt
# geometric mean uses public default-salt reference costs. The DQI range substitutes
# each measured DQI cost in turn while holding the other two costs at their local
# default-salt values. This range describes the tested salts. Kaggle leaderboard
# scores are calculated separately. [Reference costs and public receipts](https://www.kaggle.com/code/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051)

# %% [code] (cell 17)
RECEIPTS = {
    "invsqrt": [
        {
            "salt": "default",
            "score": 60566.49055755214,
            "num_qubits": 36,
            "toffoli_equivalent": 1682.4025154875594,
            "toffoli_count": 1446.3117210717205,
            "verified_shots": 200540928,
            "worst_error_over_tolerance": 0.9988234118645649,
            "circuit_sha256": "c52e0b946cdd58bff7453e7b5db64c81f59cf7d7f0595263b309f575ef361bbc"
        },
        {
            "salt": "tutorial-1",
            "score": 60566.510389593604,
            "num_qubits": 36,
            "toffoli_equivalent": 1682.4030663776002,
            "toffoli_count": 1446.3122719617613,
            "verified_shots": 200540928,
            "worst_error_over_tolerance": 0.9988234118645649,
            "circuit_sha256": "c52e0b946cdd58bff7453e7b5db64c81f59cf7d7f0595263b309f575ef361bbc"
        },
        {
            "salt": "tutorial-2",
            "score": 60566.534695494905,
            "num_qubits": 36,
            "toffoli_equivalent": 1682.403741541525,
            "toffoli_count": 1446.312947125686,
            "verified_shots": 200540928,
            "worst_error_over_tolerance": 0.9988234118645649,
            "circuit_sha256": "c52e0b946cdd58bff7453e7b5db64c81f59cf7d7f0595263b309f575ef361bbc"
        }
    ],
    "dqi": [
        {
            "salt": "default",
            "score": 306423123329.58777,
            "num_qubits": 900,
            "toffoli_count": 316111.1348046875,
            "verified_shots": 102400,
            "value_errors": 1,
            "phase_errors": 0,
            "repetition_factor": 1.1967314991687559,
            "circuit_sha256": "3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f"
        },
        {
            "salt": "tutorial-1",
            "score": 305023203875.583,
            "num_qubits": 900,
            "toffoli_count": 316112.1079394531,
            "verified_shots": 102400,
            "value_errors": 0,
            "phase_errors": 0,
            "repetition_factor": 1.1912604648115832,
            "circuit_sha256": "3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f"
        },
        {
            "salt": "tutorial-2",
            "score": 306422864254.9822,
            "num_qubits": 900,
            "toffoli_count": 316110.8675390625,
            "verified_shots": 102400,
            "value_errors": 1,
            "phase_errors": 0,
            "repetition_factor": 1.1967314991687559,
            "circuit_sha256": "3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f"
        },
        {
            "salt": "tutorial-3",
            "score": 306425962093.5721,
            "num_qubits": 900,
            "toffoli_count": 316114.0633203125,
            "verified_shots": 102400,
            "value_errors": 1,
            "phase_errors": 0,
            "repetition_factor": 1.1967314991687559,
            "circuit_sha256": "3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f"
        },
        {
            "salt": "tutorial-4",
            "score": 305020134069.95764,
            "num_qubits": 900,
            "toffoli_count": 316108.9265332031,
            "verified_shots": 102400,
            "value_errors": 0,
            "phase_errors": 0,
            "repetition_factor": 1.1912604648115832,
            "circuit_sha256": "3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f"
        },
        {
            "salt": "tutorial-5",
            "score": 306424249046.99304,
            "num_qubits": 900,
            "toffoli_count": 316112.2961132813,
            "verified_shots": 102400,
            "value_errors": 1,
            "phase_errors": 0,
            "repetition_factor": 1.1967314991687559,
            "circuit_sha256": "3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f"
        },
        {
            "salt": "tutorial-6",
            "score": 305026211149.8061,
            "num_qubits": 900,
            "toffoli_count": 316115.22454101563,
            "verified_shots": 102400,
            "value_errors": 0,
            "phase_errors": 0,
            "repetition_factor": 1.1912604648115832,
            "circuit_sha256": "3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f"
        },
        {
            "salt": "tutorial-7",
            "score": 305022881286.66986,
            "num_qubits": 900,
            "toffoli_count": 316111.7736230469,
            "verified_shots": 102400,
            "value_errors": 0,
            "phase_errors": 0,
            "repetition_factor": 1.1912604648115832,
            "circuit_sha256": "3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f"
        }
    ],
    "dfthcsos": [
        {
            "salt": "default",
            "score": 249036178.10538203,
            "lambda_eff": 46.91059989854128,
            "toffoli_count": 13108.0,
            "num_qubits": 405,
            "submission_sha256": "381122a90c2cb3e9c96b574db0e49e35355ec5328f721be5ebcbaeaea01d514d",
            "error_1": 0.01999999999062855,
            "error_2": 0.019999999990027585,
            "E_gap": 3.914898000013636
        },
        {
            "salt": "public-sota-1",
            "score": 249036178.10538203,
            "lambda_eff": 46.91059989854128,
            "toffoli_count": 13108.0,
            "num_qubits": 405,
            "submission_sha256": "381122a90c2cb3e9c96b574db0e49e35355ec5328f721be5ebcbaeaea01d514d",
            "error_1": 0.01999999999062855,
            "error_2": 0.019999999990027585,
            "E_gap": 3.914898000013636
        },
        {
            "salt": "public-sota-2",
            "score": 249036178.10538203,
            "lambda_eff": 46.91059989854128,
            "toffoli_count": 13108.0,
            "num_qubits": 405,
            "submission_sha256": "381122a90c2cb3e9c96b574db0e49e35355ec5328f721be5ebcbaeaea01d514d",
            "error_1": 0.01999999999062855,
            "error_2": 0.019999999990027585,
            "E_gap": 3.914898000013636
        }
    ]
}

REFERENCE_COST = {
    "invsqrt": 2076774.233715282,
    "dqi": 24439463583672.93,
    "dfthcsos": 3355599588.3155365,
}


def overall_score(costs):
    return math.prod(REFERENCE_COST[task] / costs[task] for task in REFERENCE_COST)**(1/3)


if all(RECEIPTS.values()):
    default_costs = {task: rows[0]["score"] for task, rows in RECEIPTS.items()}
    for task, rows in RECEIPTS.items():
        print(f"{task:10s} | {len(rows)}/{len(rows)} local salts passed | "
              f"default cost {default_costs[task]:,.4f} | "
              f"{REFERENCE_COST[task] / default_costs[task]:.4f}× reference improvement")
    print(f"Default-salt geometric mean: {overall_score(default_costs):.5f}")
    sampled_scores = [overall_score({**default_costs, "dqi": row["score"]})
                      for row in RECEIPTS["dqi"]]
    print(f"Local DQI salt range, with other tasks fixed: "
          f"{min(sampled_scores):.5f} to {max(sampled_scores):.5f}")
    print(f"Mean across these local DQI salts: {sum(sampled_scores) / len(sampled_scores):.5f}")
    for row in RECEIPTS["dqi"]:
        errors = row["value_errors"] + row["phase_errors"]
        print(f"  {row['salt']:10s} {errors} failed shots out of {row['verified_shots']:,} | "
              f"cost {row['score']:,.0f}")
    chemistry = RECEIPTS["dfthcsos"][0]
    error_slack_mha = 1000 * (0.02 - max(chemistry["error_1"], chemistry["error_2"]))
    gap_slack_ha = chemistry["E_gap"] - 3.914898
    print(f"Chemistry margin below the 20 mHa error limit: {error_slack_mha:.2e} mHa")
    print(f"Chemistry margin above the strict energy gap floor: {gap_slack_ha:.2e} Ha")

# %% [markdown] (cell 18)
# ## Credits
# 
# Syed Asad Ali built the original generator and compiler lines. maoxin123, The Loose
# Goose, goodpjw2008 and their upstream contributors built the public artifacts used in
# this walkthrough. The code above emits the full upstream NOTICE, detailed lineage and
# the Apache 2.0 license alongside the ZIP. [Upstream notice and license metadata](https://www.kaggle.com/datasets/konradbhopenottaken/qcc-light-mu-selector-dqi)
# 
# The tutorial code is released under the Apache License, Version 2.0.
# 
# Evgeny Dvorkin contributed the V91 chemistry coefficient refinement. The archive
# retains goodpjw2008's matched loader family. [V91 credits](https://www.kaggle.com/code/evgendvorkin/google-quantum-ai-deep-eda-with-analogies)
