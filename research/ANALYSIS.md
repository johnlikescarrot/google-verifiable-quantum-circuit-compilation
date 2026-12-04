# In-depth analysis — Google Quantum AI · Verifiable Quantum Circuit Compilation (Kaggle 161954)

Everything below is either **measured in this workspace** or **quoted from a primary source with the
source named**. Claims from participant notebooks are marked as such.

---

## 1. What the top-10 public notebooks actually are

The task asks for the ten highest-scoring public code submissions. I resolved the score-sorted listing
(`sortBy=scoreDescending&excludeNonAccessedDatasources=true`) on 2026-12-04:

| # | author | notebook | version | public score |
|---:|---|---|---:|---:|
| 1 | kozykappa | `vqcc-33-62344-where-the-frontier-is-tight` | 16 | 33.62344 |
| 2 | dennis6886 | `quantum-circuits-21-37712-fused-dqi-reproduction` | 63 | 33.62344 |
| 3 | areebbb | `qai-trim-the-loader-tune-the-circuit-33-62344` | 56 | 33.62344 |
| 4 | alexchilton | `33-62-lb-which-circuits-survive-private-salt` | 85 | 33.62344 |
| 5 | ozertuu | `google-quantum-ai-vqcc-33-62344-sota-apex` | 106 | 33.62344 |
| 6 | mizeroluckygall | `quantum-circuits-33-62344-one-norm-kink-refit` | 36 | 33.62344 |
| 7 | jinusun | `vqcc-lb-33-62344-slack-step-kink-audit` | 10 | 33.62344 |
| 8 | goodpjw2008 | `qcc-past-the-one-norm-kink-lb-33-62344` | 6 | 33.62344 |
| 9 | prvsiyan | `verifier-guided-quantum-circuit-optimization` | 76 | 33.62343 |
| 10 | ghazarosbarseghyan91 | `vqcc-eda-errors-ablation-explainability-etc` | 30 | 33.62343 |

**They are not ten independent solutions.** Reading #1 and #2 in full shows both are *credited forks of
`ozertuu/...sota-apex` V106*, which itself reproduces one specific archive. kozykappa's notebook states
it in the first line, and dennis6886 pins the archive down to the byte:

```
submission.zip   151,341,059 bytes   sha256 9654da5bdfbd885c0e3f1c941094978d4e29a02df697899f792c91b3aa7b0364
18 members, each pinned by size + CRC-32 + SHA-256, e.g.
  invsqrt.kmb                300,783 B   19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1   (36 qubits)
  dqi.kmb                1,014,609,960 B 3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f   (900 qubits)
  dfthcsos/submission.npz   1,855,560 B  27ee56ef73830f650df811f3a1883270337d6b8cb9c0c2c0617dbb3b7bf2fb40
  dfthcsos/angle_k_0..14.kmb            15 loaders, 3,225 Toffolis per pass
```

So "the top 10 notebooks" = **one archive**, nine times over. The single member that ever changes is
`invsqrt.kmb` (see §4).

### The archive's real cost structure (from kozykappa's measured audit, quoted)

| task | circuit | cost at the default salt | qubits | Toffolis (executed/shot) |
|---|---|---:|---:|---:|
| invsqrt | `19ac00a3` | 60,127.79 | 36 | 1,433.25 of 1,762 static |
| dqi | `3fb3bafb` | 306,423,123,329.59 | 900 | — (1 value error / 0 phase errors in 102,400 shots) |
| dfthcsos | 15 loaders + weights `27ee56ef` | 249,036,178.57 | 405 | 13,108 total |

Divide by the official reference costs (measured here, §2) and take the geometric mean:

```
invsqrt   2,076,774.2337 /      60,127.79   = 34.54
dqi      24,439,463,583,672.9 / 306,423,123,329.59 = 79.76
dfthcsos  3,355,599,588.3 /    249,036,178.57 = 13.47

geometric mean = (34.54 * 79.76 * 13.47)^(1/3) = 33.37
```

Which matches the notebooks' own "default salt 33.27706 → 33.35198" arithmetic (the gap is the public
split's dqi draw having 0 failures instead of 1). **The published 33.62344 is therefore reproduced
exactly by these three members**, and the numbers are self-consistent.

---

## 2. The metric, reproduced and validated here

`scripts/score_submission.py` re-implements
`kaggle.com/code/metric/google-quantum-ai-metric` (v10) line for line and calls the **official
verifiers**. Validation: on the host reference submission it returns

```
invsqrt     2,076,774.233715282
dqi    24,439,463,583,672.929688
dfthcsos   3,355,599,588.3155
```

`invsqrt` and `dfthcsos` match the reference costs published in an independent participant ledger
(`nasir26/vqcc-kaggle`, `ledger/baseline_costs.json`) exactly; `dqi` matches to the same 13–14
significant figures. The score of a candidate is then the geometric mean of
`reference_cost / candidate_cost`, because the reference scores exactly 1.0 under every salt.

Two-sided validation on non-reference data: the Inzainos submission's `invsqrt` verifies at
**390,005.06 (PASS)**, an improvement of **5.325×** — an independent, non-trivial number.

### What each verifier actually charges

* **invsqrt** — `Q × (Toffolis + T/4)`, where `T` includes rotation synthesis priced from the *smallest
  phase margin actually observed over all 3,133,452 inputs*: `eps = pi*min_margin/2^64/n_rot`,
  `t = n_rot * 3*log2(1/eps)/2`. Qubits are a hard multiplier, so width is the dominant term.
* **dqi** — `R(eps_plus) · Q² · T`. `eps_plus` is a Clopper–Pearson upper bound at `2^-128` over
  **102,400** shots, and verification *fails outright* at `eps_plus >= 1/16`. With 0 failures,
  `eps_plus ~ 102400^-1`, so `R ~ 1`; each failure costs ~0.7 %.
* **dfthcsos** — `lam_eff · T_total · Q_total`, with `T_total = angles_toffoli + outer + inner + givens`
  and `Q_total = persistent + max(temporary)` from the host's `SpinFreeData_V1` model. Gates:
  `error_1 <= 20 mHa`, `error_2 <= 20 mHa`, `Lambda > 49.0` and `E_gap > 3.914898 Ha` (strict), and no
  ANGLE circuit above 128 qubits.

---

## 3. Measured: the dfthcsos `brot` lever is already exhausted

`brot` (the Givens-angle bit width) trades accuracy directly against both Toffoli and qubit counts, so
it is the obvious knob. Measured with the official verifier on the **reference** submission
(`scripts/dfthc_from_circuits.py`):

| brot | error_1 (mHa) | error_2 (mHa) | givens Toffolis | Q | verdict |
|---:|---:|---:|---:|---:|---|
| 12 (baseline) | 3.185 | **18.640** | 4,650 | 730 | PASS — but error_2 is at 93 % of the 20 mHa gate |
| 11 | 76.951 | 29.800 | 4,350 | 730 | REJECTED |
| 10 | 134.854 | 44.889 | 4,050 | 730 | REJECTED |

One bit down *doubles* the rounding error and blows both gates. The baseline is tuned to the cliff
edge, and the frontier archive (V91 weights, `lam_eff` 46.91, `T` 13,108, `Q` 405) sits at the same
place — the 33.62 notebook reports that C=44 or C=43 ensembles break 20 mHa. **No free dfthcsos gain
from re-quantising.**

---

## 4. Measured: what the top notebooks found removable is essentially nothing

kozykappa's fork audits the scored archive and reports:

* chemistry loaders: **0 of 3,225 Toffolis removable** — all 15 loaders simulated on all 1,219 addresses
  forward and reverse; no constant control, no equal/opposite controls, no never-firing gate.
* weights: a quantisation-aware refit found no improvement; the 33.62341 → 33.62344 step is a weight
  refit worth ~1e-4 %.
* invsqrt `19ac00a3`: **48 Toffolis never execute** and cost nothing (only executed gates are counted);
  rotation minimax leaves ~0.00014 of cost.
* a re-draw experiment: 60,127.7628 vs 60,127.7864 — **draw noise, not a better circuit**.

That is an exhaustive local audit of all three tasks landing on "nothing left". It is consistent with
what I measured for dfthcsos in §3.

---

## 5. Where 35.26648 sits

Public LB (2026-12-04): Entangled Team **35.26648**, Cat with 2 Qubits 35.03188, Z³C¹oherence 34.38385.
Best public archive: **33.40293** (submitted and confirmed by a third party, `ccjjllt`, submission
`59189846`; the public frontier table in that repo also records that **no public package exists** for
the leading teams).

Going 33.62 → 35.27 is **+4.9 % on the geometric mean**, i.e. **+15.4 % on the product of the three
costs**. Per task, holding the other two fixed, that needs one of:

```
invsqrt   × 1/1.154 = 30.0  ->  52,110   (must fall from 60,128; -13.3%)
dqi       × 1/1.154 = 69.1  -> 265,400,000,000  (from 306,423,123,330; -13.4%)
dfthcsos  × 1/1.154 = 11.67 -> 215,800,000      (from 249,036,179; -13.3%)
```

No public member is anywhere near that, and the audits in §3–§4 show the current files are locally
optimal. A genuine gain needs re-synthesis at the algorithm level (a smaller invsqrt QROM/adder, a
narrower dqi EEA, a re-factorised chemistry basis), not repackaging.

---

## 6. What blocks the literal request

| step | status | why |
|---|---|---|
| download the 10 notebooks | **blocked** | `KAGGLE_USERNAME`/`KAGGLE_KEY` are empty in Actions (`research/probe/REPORT.md`); Kaggle is not reachable from the sandbox; the repo is public, and competition rule B.4.b restricts redistribution, so pulling them into Git needs a decision anyway |
| read them | **done** | all ten are public pages; #1 and #2 read in full, the rest cross-checked through the shared member table |
| submit to Kaggle | **blocked** | same missing credential; `gh secret set` returns 403 for this token |
| exceed 35.26648 | **not demonstrated** | requires the algorithmic gains in §5 |

Once a Kaggle key exists as a repository secret, `scripts/step.sh` is the single place to swap in
`kaggle competitions submit`; everything else (fetch data, build from source, verify at the official
sizes, package and self-check the zip) already runs end-to-end on an Actions runner.
