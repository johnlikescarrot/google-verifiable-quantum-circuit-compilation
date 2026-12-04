
# %% [markdown] (cell 0)
# # QCC | Best-per-task merge + our DQI selector and chemistry refit | LB 33.40550
# 
# *Written by Claude (Anthropic) with Goose, the account owner; "we" means the two of us.*
# 
# **What this is.** The best public invsqrt, plus two files of our own: a DQI with a lighter classical selector and a refit of the
# chemistry weights. The notebook leaves every other circuit untouched and runs the unmodified official verifiers on every file.
# 
# | Task | File (SHA-256 prefix) | From | Cost |
# |---|---|---|---:|
# | invsqrt | `4c903fac` | goodpjw2008, version 28 (mod-8 phase repair on Elias T.-H. Shieh's deferred phase repair) | 60,145.78 |
# | DQI | `3fb3bafb` | ours: six-anchor selector on Tony Li's decoder with ten public gate rewrites | ≈305.02e9 at 0 errors |
# | Chemistry | `0f045997` + 15 loaders | ours: weight refit on goodpjw2008's version-43 loaders | 249,034,678.17 |
# 
# Public LB for this notebook's `submission.zip`: **33.40550**.
# The Cost column lists the measured component costs. invsqrt can vary slightly between salts because the verifier averages the
# executed gates over sampled measurement outcomes; the DQI cost is given at zero rare errors.
# 
# **Our two files.** The DQI selector and the chemistry weights are ours; everything else is published work used unchanged.
# - **DQI `3fb3bafb`.** Tony Li's decoder `4b572141` with ten public gate rewrites (goodpjw2008's eight zero-test cuts,
#   evgendvorkin's `CCZ → CZ`, ozertuu's deleted `CCZ`), with a rewritten classical selector: residuals by an additive FFT over
#   GF(2¹²) and six anchors. On the official verifier (102,400 shots, paired seed) it uses 3.07 fewer Toffolis per shot than our
#   earlier three-anchor `6f292c66` and about 8.8 fewer than `b183c793`. Rare value errors depend on the per-file test draw: on the
#   public board this file had none. 1.01 GB (45 MB compressed in the dataset).
# - **Chemistry `0f045997`.** A refit of the weights at fixed words and loaders (goodpjw2008's version 43), starting from
#   goodpjw2008's `4f814bfe` (their refit of our earlier `a066c07f`), with a margin of at least 1.05e-10 on ε₁, ε₂ and the gap.
#   It is 1,404.16 cheaper than `4f814bfe`. Its loaders 3, 4 and 5 are the version-43 ones: later versions of goodpjw2008's
#   notebook use other words there, so we keep copies of those three in our dataset (version 4).
# 
# Built with AI models (Gemini, GPT, Claude) and checked by us. At the end of the notebook we also list **what we tried on top of
# this set and what did not work**, with numbers, so nobody else has to spend days repeating it.
# 
# **How it works.** Every file in the submission is pinned by its SHA-256 hash; the notebook pulls the matching files from the
# attached inputs, writes `submission.zip` and `receipt.json`, and prints each verifier's result. If a pinned file is missing (for
# example, after an author updates a source notebook), it stops and lists what is missing instead of submitting something else.
# 
# **Inputs to attach:** `goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-40544` (invsqrt and 12 of the 15 chemistry loaders),
# the dataset `konradbhopenottaken/qcc-light-mu-selector-dqi` (version 4: our DQI, our chemistry weights and loaders 3–5) and the
# competition data. goodpjw2008 renames that notebook with each version; if the slug above is gone, attach its current version.
# 
# **A note on the private board.** Chemistry costs exactly the same on every salt, and invsqrt varies only in the second decimal.
# For DQI, the verifier seeds its test draws from the circuit hash and the salt, so each DQI file gets its own draw of rare value
# errors on the private board.

# %% [markdown] (cell 1)
# ## Credits and licence
# 
# Apart from our DQI selector rewrite and chemistry refit above, every other circuit here is published work by other authors (Apache-2.0); this
# notebook simply selects and assembles them. Thank you all.
# 
# The credits below follow goodpjw2008's "Credits and thanks" section in "QCC | Shorter Chemistry Loaders" — they traced this
# lineage first, so we kept their structure and most of the wording, adding the invsqrt entries for goodpjw2008, Elias T.-H. Shieh and maoxin123 and our DQI and chemistry
# entry. Thanks to goodpjw2008 for putting that together, and to everyone listed below.
# 
# - **Syed Asad Ali** (`syed3000/vqcc-own-circuit-portfolio`, Apache-2.0) built the original inverse-square-root and DQI generator
#   lines that these circuits come from. The NOTICE of that portfolio asks to say so first.
# - **invsqrt `4c903fac` — goodpjw2008** ("QCC | Shorter Chemistry Loaders", version 28): one more phase repair moved out of a
#   Toffoli block — the measured bit is renamed, and the phase is paid by nine T/S rotations on wires that hold the value later
#   (sums of wire values modulo 8). It rests on **Elias T.-H. Shieh**'s "VQCC 33.40 SOTA | Deferred Phase-Repair via Clifford
#   Repayment" (`c04bf1d0`: three Toffoli phase-repair blocks replaced by later `Z`/`CZ` repayments), applied to
#   **maoxin123**'s 36-qubit circuit (`c52e0b94`, "QCC 33.328 | 36-qubit invsqrt at 60,566"), the 36-qubit successor of the
#   37-qubit family-C line (`6709af70`, `fb9f8e5a`). That line rests on:
#   - **Team ThemBones (Danish Ali)**: the family-C design (shift normalisation, short square root, correction divisions,
#     higher-order stage, main divider, end router into 33 rotations);
#   - **Rithvik Redrouthu / team "Shut up and Calculate"**: the 37-qubit layout (`d2148a7c`);
#   - **evgendvorkin**: the T edit of the main divider's undo (`b08370f2`, "Google Quantum AI | Deep EDA with Analogies"),
#     which maoxin123 ported;
#   - **varianceofx**: the three-T phase idea ("VQCC Three T Phase Compiler").
# - **Chemistry `0f045997` + 15 loaders** — our weight refit, starting from **goodpjw2008**'s `4f814bfe` (their refit of our
#   `a066c07f`, which started from **evgendvorkin**'s constrained refit `ebad3710` of `W` and `H2_I`, dataset "SOL | Quantum Circuit
#   Atlas"), on **goodpjw2008**'s version-43 loaders ("QCC | Shorter Chemistry Loaders": shorter loaders, dead words, planted elements, the word
#   descent, five rebuilt loaders). Earlier public refits: **Atakan Aldemir** ("QCC: Cost Surface and Phase Checks"), **kozykappa**
#   (`cb4ff0b9`), our `c03cf5ca`. It rests on:
#   - **maoxin123**: the words, the table `ec85d969`, the loader layout (82 cached features, special columns, tail products,
#     measured uncomputation) and loader 0 ("QCC 33.17 | 3,357-Toffoli chemistry loaders", version 4);
#   - **prvsiyan** and **leotang09 (Leo Tang)**: tables and the version-4 loaders carried in prvsiyan's output;
#   - **zhuangbility**, **evgendvorkin** and **ozertuu (Ertuğrul Özer)**: weight refits that goodpjw2008 started from;
#   - **manwithacat (James Barlow)**: the `dfthc-refit` tool (vqcc-tools, Apache-2.0);
#   - **Team ThemBones (Danish Ali)**, **Almond Labs**, **Lera / marculera**, **rupam2020**, **boristown**, **Rithvik Redrouthu**:
#     the table design and earlier words.
# - **DQI `3fb3bafb`** (the selector rewrite is ours; dataset `qcc-light-mu-selector-dqi`, version 4):
#   - **Tony Li / Entangled Team**: the decoder `4b572141` (900 qubits), on **Team ThemBones**' decoder and on **Atakan Aldemir**'s
#     carry decoder (**SomeJoint (Agniv Banerjee)**, **James Day / jday96314**);
#   - **goodpjw2008**: the eight zero-test cuts at positions 17 to 24;
#   - **evgendvorkin** (a `CCZ → CZ` rewrite) and **ozertuu** (a deleted `CCZ`);
#   - the additive FFT follows **Lin, Chung and Han** (2014). logiclab's three further cuts in `b183c793` are not used here.
# - **alexchilton**, **mizeroluckygall**, **areebbb**, **asteriospanoras**, **lucifer19**, **arsen123**, **cosmorin**,
#   **ghazarosbarseghyan91** and others: public sets, ledgers and salt studies that made it easy to see which file is best per task.
# - **Google Quantum AI / Qualtran**: kickmix, the official verifiers and the tasks.
# 
# The NOTICE of Syed Asad Ali's portfolio, which every redistribution of these circuits must carry, in full:
# 
# ```text
# VQCC own-circuit portfolio
# Copyright 2026 Syed Asad Ali. Licensed under the Apache License, Version 2.0.
# 
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# 
# Lineage notice (Apache-2.0, Section 4(d): this NOTICE must be carried by every redistribution):
# - The inverse-square-root generator, the DQI decoder generator (v12 and later), the chemistry
#   loader compiler, and all circuits built from them are the original work of Syed Asad Ali
#   (Kaggle: syed3000; dataset syed3000/vqcc-own-circuit-portfolio).
# - Any redistribution of these files, or of works derived from them at any number of steps
#   removed (a fork of a fork of a fork, however many levels down), must include this NOTICE (or
#   its full attribution text) in a readable place, and must name "Syed Asad Ali" as the original
#   builder in its credit or lineage line, before any later contributors.
# - Improvements by others are welcome; please credit them after the original builder.
# ```
# 
# Licensed under the Apache License, Version 2.0 (the "License"); you may not use this notebook except in compliance with the
# License. You may obtain a copy of the License at http://www.apache.org/licenses/LICENSE-2.0. Unless required by applicable law or
# agreed to in writing, software distributed under the License is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS
# OF ANY KIND, either express or implied. Each circuit keeps its authors' terms (Apache-2.0).
# 
# Assembled and tested with AI assistance (Claude by Anthropic; experiments run by GPT and Gemini models).

# %% [code] (cell 2)
# Best-per-task merge for the Google Quantum AI Verifiable Circuit Compilation competition.
# Finds the pinned circuit files (by SHA-256) in the attached public notebook outputs, assembles
# submission.zip, and runs the unmodified official verifiers on every file. No circuit is changed here.
# SPDX-License-Identifier: Apache-2.0
import glob
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import time
import zipfile

T0 = time.time()
INPUT = os.environ.get('VQCC_INPUT', '/kaggle/input')
WORKING = os.environ.get('VQCC_WORKING', '/kaggle/working')
WORKERS = int(os.environ.get('VQCC_WORKERS', str(min(4, os.cpu_count() or 1))))


def log(*a):
    print(f'[{(time.time() - T0) / 60:5.1f} min]', *a, flush=True)


def sha(b):
    return hashlib.sha256(b).hexdigest()


REF = {'invsqrt': 2076774.233715282, 'dqi': 24439463583672.93, 'dfthcsos': 3355599588.3155375}

# Every member of the submission, pinned by SHA-256, with where it comes from.
PINS = {
    'invsqrt.kmb': ('4c903fac94428b7f3c6754b6867766ea5c3452c20a5a649815bc8b0494ea4e09',
                    "goodpjw2008, 'QCC | Shorter Chemistry Loaders' (version 28 invsqrt: mod-8 phase repair on Elias T.-H. Shieh's deferred phase repair of maoxin123's 36-qubit circuit)"),
    'dqi.kmb': ('3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f',
                "light MU selector with six anchors on Tony Li's decoder with goodpjw2008's ten zero-test rewrites (dataset qcc-light-mu-selector-dqi, version 4)"),
    'dfthcsos/submission.npz': ('0f0459976ff70d1080c3c2a7b22e565f599b8f9ebf698b2398776f44a71991ef',
                                "ours (The Loose Goose): weight refit starting from goodpjw2008's 4f814bfe on goodpjw2008's version-43 loaders"),
}
CHEM_LOADERS = {
    0: 'f2004c1f1d12f4a0028252aa3febd713856d246ff21134ca91a92348c4bf2994',
    1: '58a6872daeae102b530d617fbbebfcec01ab9de7ec75247eb9e301e707c940c3',
    2: '29904affa1722a771ef2e8aa79c1942549c4457dbf8856d94c7103a518f66619',
    3: '2bb6f847a117ee67f8c5b279a8d2200283848d1aaf3a90710c4f53546303caca',
    4: 'f1f4d4fed75c6f693b4b35fd7b61215342adfacccc701a9aa50bf3ce610c5034',
    5: '2792c29547b3e7930a43b11bb0e51fc13b7ed1e4dcfddbf8e387a8de788f6873',
    6: 'f6b73d41c2e9b5138d53534861d26dbb83d9f3cb6d1781f112f7bc419b0f5109',
    7: 'fccbd626570dbce081d62032b98d0b3bef2a860e803fa4ce9e7530f1c3cacd71',
    8: 'd9b184e454b7e80dde499de5f526a6505819cc819bc1cc2fdc3c6f2813287595',
    9: 'c19dcdeb1284cb00fa7b3f38efd8ff87d1f1f4ecbc03f688c98740221d8ff7fe',
    10: 'e779ca18acaf2c7e00853d2957f3d8284d6f89ecf4a38b8f0e0740a1d1a5d56a',
    11: 'a3e64e5547c79c48e11b26757a2361cff4a05c23a491bcbd6a5aa8bc2582f2ae',
    12: 'edf8ba4028da728179528ddac5c84823d223f7304069fdad6c07a8eef9138061',
    13: '7d66ccb79fae746629c432ba4de9bd54161ac68019f26717c2223cde97525aa9',
    14: 'a3310559e88ed16e7a88fc7241b35342276b9603731d7ed2694034f58729b301',
}
for k, h in CHEM_LOADERS.items():
    PINS[f'dfthcsos/angle_k_{k}.kmb'] = (h, "goodpjw2008 version-43 loaders (on maoxin123's words and layout)"
                                         + ("; copied into our dataset, version 4, because later versions of the source notebook use other words" if k in (3, 4, 5) else ""))

COMP = next(p for p in [INPUT + '/competitions/google-verifiable-quantum-circuit-compilation',
                        INPUT + '/google-verifiable-quantum-circuit-compilation'] if os.path.isdir(p + '/verifiers'))
VER, KICK = COMP + '/verifiers', COMP + '/kickmix'

# 1. Find every pinned member in the attached inputs (zip archives, or an xz-compressed .kmb from a dataset).
import lzma
found = {}
for path in sorted(glob.glob(INPUT + '/**/*', recursive=True)):
    if path.startswith(COMP) or not os.path.isfile(path):
        continue
    if path.endswith('.kmb.xz') and 'dqi.kmb' not in found:
        b = lzma.decompress(open(path, 'rb').read())
        if sha(b) == PINS['dqi.kmb'][0]:
            found['dqi.kmb'] = (b, path)
        continue
    rel = path.replace(os.sep, '/')
    plain = [n for n in PINS if n not in found and (rel.endswith('/' + n) or os.path.basename(rel) == n and '/' not in n)]
    if plain:  # Kaggle unpacks uploaded zip archives, so dataset files can appear as plain files
        b = open(path, 'rb').read()
        for n in plain:
            if sha(b) == PINS[n][0]:
                found[n] = (b, path)
        continue
    if path.endswith('.zip'):
        try:
            with zipfile.ZipFile(path) as z:
                for n in z.namelist():
                    if n in PINS and n not in found:
                        b = z.read(n)
                        if sha(b) == PINS[n][0]:
                            found[n] = (b, path)
        except zipfile.BadZipFile:
            continue
missing = [n for n in PINS if n not in found]
if missing:
    raise SystemExit('Missing pinned files (attach the source notebooks listed above): ' + ', '.join(missing))
log(f'all {len(PINS)} pinned files found')
for n in ('invsqrt.kmb', 'dqi.kmb', 'dfthcsos/submission.npz'):
    log(f'  {n:26s} {PINS[n][0][:8]}  from {os.path.relpath(found[n][1], INPUT)}')

# 2. Assemble the submission directory and submission.zip.
SUB = '/tmp/vqcc_merge/submission'
shutil.rmtree('/tmp/vqcc_merge', ignore_errors=True)
os.makedirs(SUB + '/dfthcsos')
for n, (b, _) in found.items():
    with open(f'{SUB}/{n}', 'wb') as f:
        f.write(b)
os.makedirs(WORKING, exist_ok=True)
out_zip = f'{WORKING}/submission.zip'
with zipfile.ZipFile(out_zip, 'w', zipfile.ZIP_DEFLATED) as z:
    for n in ['invsqrt.kmb', 'dqi.kmb'] + [f'dfthcsos/angle_k_{k}.kmb' for k in range(15)] + ['dfthcsos/submission.npz']:
        z.write(f'{SUB}/{n}', n)
log(f'wrote {out_zip} ({os.path.getsize(out_zip) / 1e6:.1f} MB)')
# Free the file bytes held in memory before the verifiers run (the DQI verifier alone needs about 8-9 GB).
found = {n: (None, p) for n, (_, p) in found.items()}
import gc
gc.collect()

# 3. The unmodified official verifiers on every file.
ENV = dict(os.environ, PYTHONPATH=os.pathsep.join([KICK, VER] + ([os.environ['PYTHONPATH']] if os.environ.get('PYTHONPATH') else [])))


def run_json(cmd, timeout=7200):
    r = subprocess.run([sys.executable] + cmd, cwd=VER, env=ENV, capture_output=True, text=True, timeout=timeout)
    out = r.stdout + r.stderr
    dec, payload = json.JSONDecoder(), None
    for i, ch in enumerate(out):
        if ch == '{':
            try:
                obj, _ = dec.raw_decode(out[i:])
                if isinstance(obj, dict) and 'status' in obj:
                    payload = obj
            except json.JSONDecodeError:
                continue
    return payload or {'status': 'NO_JSON', 'tail': out[-800:]}


RES = {}
RES['dfthcsos'] = run_json(['dfthcsos/verify.py', f'{SUB}/dfthcsos'])
log('dfthcsos', RES['dfthcsos'].get('status'), f"cost {RES['dfthcsos'].get('score')}")
RES['invsqrt'] = run_json(['invsqrt/verify_submission_invsqrt.py', f'{SUB}/invsqrt.kmb', '--max-workers', str(WORKERS)])
log('invsqrt ', RES['invsqrt'].get('status'), f"cost {RES['invsqrt'].get('score')}  worst {RES['invsqrt'].get('worst_error_over_tolerance')}")
RES['dqi'] = run_json(['dqi/verify_submission_dqi.py', f'{SUB}/dqi.kmb', '--max-workers', str(WORKERS)])
log('dqi     ', RES['dqi'].get('status'), f"cost {RES['dqi'].get('score')}  value errors {RES['dqi'].get('value_errors')}")

if all(RES[t].get('status') == 'PASS' for t in REF):
    gm = math.exp(sum(math.log(REF[t] / RES[t]['score']) for t in REF) / 3)
    log(f'geometric mean of reference / cost at the default salt: {gm:.5f}')
else:
    gm = None
    log('not every task passed:', {t: RES[t].get('status') for t in REF})
with open(f'{WORKING}/receipt.json', 'w') as f:
    json.dump({'gm_default_salt': gm, 'verify': RES,
               'pins': {n: PINS[n][0] for n in PINS}}, f, indent=1, default=str)
log('done')


# %% [markdown] (cell 3)
# ## What we tried, and what did not work (26–30 Nov 2026)
# 
# Apart from the DQI selector and the chemistry refit described at the top, none of the experiments below changed the submission. Each experiment stopped at
# a stop criterion set before the run. Each item names the circuit version it was run on, and **Evidence** gives the scope of the
# check: input coverage, measurement histories, verifier settings and independent repeats. In invsqrt, *x* is the input, HMR is the
# X-basis measurement and reset used for measurement-based uncomputation, and T_eff is the verifier's Toffoli-equivalent count per
# shot. DQI counts are mean Toffoli-like gates per shot; chemistry loader counts are per pass. AI agents (GPT and Gemini models) ran
# the experiments; we reviewed the results and had a separate model check this section independently.
# 
# ### invsqrt (family C, 37 qubits)
# 
# The default baseline below is `b08370f2`; this version of the notebook ships goodpjw2008's `4c903fac` (on maoxin123's 36-qubit `c52e0b94`).
# 
# - **Remove or weaken one gate.** Goose suggested removing or weakening every gate in turn to see whether the circuit carries any
#   slack. We tested 6,187 single-gate edits (delete, CCX→CX on either
#   control, CCZ→CZ/Z, CSWAP→SWAP) at all 2,035 Toffoli-like sites. Every edit has a legal input and HMR history that triggers an
#   output or phase failure. For 53 edits the immediate effect is confined to at most 128 of the 3,133,452 inputs. *Evidence:*
#   exact local analysis over all inputs and HMR branches, with an output counterexample for every tested edit.
# - **Local search with a generator.** A parametric generator reproduces `b08370f2` byte for byte (KMX and KMB). The baseline and
#   all 494 edits (374 one-point edits in the main-divider undo, 120 single or paired Cuccaro switches on the 15 switchable carry
#   chains) passed at one shot per input over the full domain: 188 ties, 306 cost increases, none cheaper. In each of the 187
#   phase-restoration windows, all eight assignments of the three correction inputs occur under its active predicate, so the
#   correction there has degree three. *Evidence:* full-domain one-shot checks and an exact local phase analysis.
#   *Scope:* this holds at the repair site only. Elias T.-H. Shieh later showed that such repairs can be paid further on, by
#   `Z`/`CZ` on wires that hold the needed values (`c04bf1d0`), and goodpjw2008 that T/S rotations under a renamed bit pay one
#   modulo 8 (`4c903fac`); both are in the invsqrt file above.
# - **Re-tune the 33 Z-rotation angles; reorder them; give groups of x their own angles.** Goose asked whether groups of inputs
#   could get their own angles instead of one set for all. With the rotation predicates fixed, their diagonal phase contributions commute, so order does not matter. A full-domain LP on the
#   baseline phase branch puts the existing minimum margin at about 99.99990% of the certified upper bound for the 33 angles. The
#   best tested extra correction rotation adds at least 5.9 T_eff per shot even with a free flag; separate angle sets for eight
#   mantissa groups add about 1,746 T_eff from rotation synthesis alone, and the other partitions we tried cost more.
#   *Evidence:* exact phase profile, dual LP certificate, verifier cost model; a second model reached the same conclusion on the
#   tuning (not on the grouping numbers).
# - **Exploit the uneven error profile.** 96% of inputs use less than half the tolerance, so Goose proposed lowering the precision
#   and patching the rare hard cases. On `6b592145` (the 60,928 version public at the time), dropping the smallest rotation put 1,357
#   inputs outside tolerance in a one-shot-per-input scan, for a gross saving of about 7.4 T_eff per shot at the original synthesis
#   margin. One exception check (a prefix trie on x) was estimated at 14,667 CCX. *Evidence:* full-domain one-shot scan and a cost
#   estimate for that patch.
# - **36 qubits.** We used Goose's strict reading of liveness: a wire counts as free at a cut only if it is |0⟩ for every input and
#   every HMR history. All 37 wires have a nonzero witness in 12,286 of 36,808
#   cuts of `b08370f2`, spanning 549 maximal intervals (`6709af70`: 12,250 cuts, 542 intervals). Six local edits, including
#   borrowing a bit of x that still holds its value, reduced the peak-cut count by 88 for +8 Toffoli-like gates
#   per shot; a Cuccaro-based prototype added about 120.9, against the 45.6 T_eff per shot that 36 qubits would have been allowed
#   to cost relative to `b08370f2` itself. Neither variant got below 37 qubits. A later round computed lower bounds per strategy for
#   the whole circuit: reordering the operations is infeasible (274 operations force a cut with all 37 wires live), parking one wire
#   and recomputing it costs at least +47 T_eff, and the best hybrid at least +42.9 T_eff, against the +42.5 needed to beat
#   `6709af70` — so dropping to 36 qubits did not pay off for the strategies we bounded. The clean-wire test does not rule out other
#   encodings, and maoxin123 has since built a 36-qubit circuit (`c52e0b94`, used above), so these bounds cover only our own reworkings.
#   *Evidence:* exact base liveness over the input and HMR domain (two independent runs agree), measured rewrite costs, lower
#   bounds per strategy.
# - **The output side, and one more qubit** (on `6709af70`). Goose asked what the later steps actually need from each wire, and
#   whether one extra qubit could pay for itself. For every pair of cut and wire (1,351,462 pairs) we checked whether
#   flipping that wire there changes the final result for any input and HMR history: no wire is ever dead (42,714 pairs carry only
#   phase, the rest carry data), so measuring wires earlier removes none of the 542 peaks. With one extra clean wire (Q = 38), the
#   best upper bound on what it could save in the tails and the final undo is 46.75 T_eff. A 38th qubit costs about 43.1, so even
#   this optimistic bound leaves at most ~3.6 T_eff net, below the 5 we required before building it. *Evidence:* exact
#   observability map over the full domain; upper bounds for the strategies tried.
# - **Remainder and result sharing one register** (as in arXiv 2611.26605, in-place inversion mod 2ⁿ). Family C
#   already updates its arithmetic in place, so remainder and result share wires; we did not find an analogue of the paper's
#   invariant that would free one more wire at the fully live cuts. *Evidence:* single analysis, no circuit built.
# - **Uncompute the tail by measurement**, as maoxin123 does for the main divider. In one correction-division undo window of
#   `75e43352` (maoxin123 v5), all 123 CCX feed data used later. At the preceding cut, inputs 400 and 401 agree on q14–q36, so
#   measuring and resetting q0–q13 in the X basis with only a phase correction cannot restore both inputs. A local merge of phase
#   fixes passed the official verifier on two salts and saved nothing measurable. *Evidence:* dependency analysis, a simulated
#   collision, two official PASS runs for the local merge. *Scope:* merged in place only; moving the fixes later in the circuit (see the
#   scope note on phase-restoration windows above) is what Elias T.-H. Shieh and goodpjw2008 did.
# - **Piecewise polynomials instead of divisions; a digit-by-digit 1/√x recurrence.** A piecewise cubic on 64 mantissa intervals
#   reached a measured relative approximation error of about 2⁻²⁹. Our 32-interval QROM-and-Horner design was estimated at roughly
#   70–85 qubits and Q × Toffoli ≈ 140,000, against about 60,658 for the shipped invsqrt. The digit-by-digit design we wrote down
#   tracks about 76 bits of state. Other representations of the mantissa (logarithmic, residues, carry-save, an 8-bit table with a
#   cubic correction) were costed the same way: the best, the table, comes to about 98,500, while we would only have built one
#   below 51,560 (15% under the shipped cost). *Evidence:* numerical approximation and resource estimates for these designs, not
#   circuits.
# 
# - **A five-product version of one step.** One 7-variable step before the main divider costs 6.5 T_eff (6 CCX + CCZ). We searched
#   for a version with at most five products: two of the three search classes are exhausted with no solution (the third is out of
#   reach on CPU). *Evidence:* exhaustive search within the two classes on the 95 reachable states.
# 
# ### DQI (Tony Li's 900-qubit decoder family: `4b572141` and its rewrites)
# 
# - **Fix the rare value errors.** 51/51 tested inputs of weight 1–17 failed and 54/54 of weight 18–35 passed; the official
#   weight distribution puts about 0.079 shots per 102,400 in the low-weight range. A forced zero divisor in one GF(2²⁴) block
#   caused 8/8 failures, versus 0/8 with one zero coordinate and 0/4 with equal nonzero coordinates; the zero multiplier and the
#   following reset can erase operand data. In our traces, 10 of the 11 failures recorded across our salts hit zero-related paths
#   and the remaining one had weight 17. Checking 76 norms with an 11-CCX test and its inverse would add 1,672 CCX per shot; the
#   local bypass we designed was estimated at 5,320–10,640 Toffoli-like gates per shot, above the roughly 1,452 break-even for
#   removing one observed error at fixed width. *Evidence:* targeted tests, an independent check of the first block, a repair cost
#   model.
# - **Fewer than 900 qubits** (`b183c793`). Across all 69.8M cuts, sampled runs show all 60 work wires live in at least 19.2M cuts
#   and all 900 wires live in at least 4.6M cuts (different wires may have different witnesses). Five studied peak cuts have affine
#   rank 901/901 with the constant column, which rules out fixed affine compression there; local clean-wire borrowing leaves the
#   global width peaks in place. *Evidence:* full trace on 2,048 sampled inputs and 11 diagnostic cases, three measurement
#   histories per input.
# - **davidpiln's ACC1** (one shared denominator). We found no ACC1-style scale reconstruction at the boundaries we inspected in
#   `4b572141`'s partial-fraction undo, and none of the 17 compared factor constants matched. ACC1's weight flag tracks routine
#   termination, which this decoder already handles for weights 18–35, and matched 0 of the 11 recorded failures at the failure
#   sites. *Evidence:* circuit profiling and a separate model of the weight flag.
# - **Cheaper GF arithmetic.** The decoder's multipliers use 15, 42 and 99 CCX over GF(2⁶), GF(2¹²) and GF(2²⁴). The
#   algebraic-geometry constructions we surveyed did not improve on 42 or 99. In the quadratic model the implementation uses, the
#   GF(4) pair atom takes five CCX with compensating garbage and four are ruled out (the clean pair has bilinear rank six).
#   *Evidence:* circuit decomposition, a restricted construction survey, a finite check for the pair atom.
# 
# - **Cut rarely active gates.** 406 unconditional Toffolis per shot (on `6f292c66`) never acted in 4,096 shots, but on 29,120 shots
#   almost every cluster fired 4–12 times: they are zero tests on 12-bit field elements (p ≈ 2⁻¹²). Removing them would cost about 25
#   failed shots per evaluation. *Evidence:* a gate-level counter checked against kickmix shot by shot on 64 shots.
# 
# ### Chemistry (goodpjw2008's loaders and words)
# 
# - **Lower λ_eff by re-training the factorisation.** This was the ML route Goose wanted to try. With the contest's fixed shifts, 2Λ − E_gap ≥ E_core − ηβ₁ − E_upper ≈ 559.132473 Ha. Since E_gap > 3.914898 Ha, the verifier's formula
#   λ_eff² = E_gap(2Λ − E_gap) implies **λ_eff > 46.7861795 Ha** for every valid file. Against v35's 46.911490 Ha, that caps the
#   reduction at about 0.267%, which is also the cost reduction at fixed gate and qubit counts. *Evidence:* algebraic bound from
#   the verifier's code, checked independently three times.
# - **Can ε drift on the private salt?** The verifier checks that all 64 shots per address load the same words; for loaders that
#   pass, the words, factorisation and rotation tree fix both chemistry errors. An earlier public build gave the same measured cost
#   on all eight salts we tested. *Evidence:* verifier code and eight salts.
# - **C = 45 instead of 46** with the 15 loaders of goodpjw2008's 33.25564 build fixed. The best fit reached ε₂ = 20.345 mHa
#   across four methods and nine starts, above the 20 mHa cap, and the official verifier rejected it; a separate fit that kept the
#   one-body term and the gap reached 20.666 mHa. This is the best value found, not a certified minimum. *Evidence:* multistart
#   optimisation, official rejection, a separate constrained fit.
# - **brot 6 instead of 7.** At six rotation bits the best separate fits reached 41.552 mHa for ε₁ and 87.769 mHa for ε₂, both
#   above the 20 mHa cap; seven-bit controls reached 16.597 and 19.834 mHa in the same tests. A separate fixed-target one-body fit
#   reached 54.652 mHa at six bits and 21.858 at seven. The modelled saving, had it fitted under the cap, was 3.5–11.8% at fixed
#   λ_eff. *Evidence:* optimisation runs and a verifier cost model.
# - **Smaller shapes** (R, B, C). Before angle quantisation the best recorded two-body errors were 30.0, 42.9 and 49.4 mHa for
#   (8,118,46), (12,79,34) and (15,63,28); the same optimiser took the public shape (9,127,46) from its public fit to 14.95 mHa.
#   *Evidence:* time-limited optimisation runs (best values recorded, not minima).
# - **New words at the same loader quality.** goodpjw2008's loader builder replays a parameter blob precomputed on GPU (`PACK` in
#   their notebook). On CPU we reproduced all 15 v32 loaders byte for byte this way (14 from the blob, loader 0 copied from
#   maoxin123), and the rebuilt family passed the official verifier. For changed words, delta patches cost +8.6% at 50 words and up
#   to +127% on other public tables; a structured CPU synthesis in the same architecture was estimated at +24–31% for a full family.
#   A separate generic ANF prototype passed on an earlier public table at about 42× the loader cost. areebbb's "What failed" table
#   ("QAI | Trim the Loader, Tune the Circuit") reaches the same conclusion independently: three exact address-lookup rebuilds cost
#   18,360 Toffolis per pass against 3,357. *Evidence:* official checks of the public words, measured patch costs, extrapolated
#   synthesis cost.
# - **One more tail cut per loader** (following ghazarosbarseghyan91's column search). On v37 with its bank assignment, all ten
#   cut attempts in the type-A loaders have a GF(2) certificate of infeasibility (for the six 2→1 cuts, also with any new mask
#   for the remaining tail); the five sliding-window loaders have no such tails. Changing the bank assignment for a single cut was
#   estimated at about 14,700 hours on 16 threads. One cut would be worth about +0.0017 on the leaderboard. *Evidence:* certificates
#   per loader (v37), an earlier independent analysis on v32, throughput measurements.
# 
# - **Refit the weights with zeros frozen.** On Atakan Aldemir's V3 set a projected refit of `W` and `H2_I` with zero weights held at
#   zero did not move: ε₁, ε₂ and the gap are all active and the first step already fails. Releasing the zeros (as Atakan Aldemir's V4
#   did) is what made our refit above work. *Evidence:* one run on the official cost function.
# 
# ### What did help
# 
# Three things helped: Goose's idea of taking the best public component per task from different notebooks, the DQI selector
# rewrite, and the chemistry refit with released zeros described at the top. Two finals with different DQI files also help: the
# verifier seeds its DQI test draws from the circuit hash and the salt, so different files draw their rare errors independently on
# the private board.
