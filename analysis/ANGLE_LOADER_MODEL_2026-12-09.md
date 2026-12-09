# The `dfthcsos` loader is priced by `batch_size`, not by `brot` — 2026-12-09

## 1. The identity that matters

```
C_dfthcsos = lambda_eff * T_total * Q_total
T_total    = 2 * toffoli_per_pass(ANGLE family) + 6 422      (outer + inner + Givens)
Q_total    = 370 + batch_size * brot                        (83 persistent + 287 temporary)
```

The two loader knobs are independent:

* **`toffoli_per_pass`** — the mean simulated Toffoli count of one forward pass of
  the `ANGLE_k` family, i.e. *synthesis quality*;
* **`batch_size`** — how many of the 75 angle columns one `ANGLE_k` circuit writes,
  which sets `angles_persistent = batch_size * brot` and therefore moves `Q_total`
  by `brot` qubits per column.

`error_1`, `error_2`, `Lambda` and `E_gap` cannot move: the verifier recovers the
angle words from the circuits and compares them with `submission.npz`, so a loader
rewrite changes *how* a word is written, never *which* word is written.

## 2. The defect this corrects

`vqcc.dfth_cost.total_costs` derived the persistent word registers as
`ceil(75 / brot) * brot`, which at `brot = 7` is `11 * 7 = 77`. The official metric
uses `batch_size * brot`, and the incumbent family is **15 five-column circuits**,
i.e. `5 * 7 = 35` qubits.

| | `batch_size = 5` (real) | `ceil(75/7) = 11` (model) |
| :--- | ---: | ---: |
| `angles_persistent` | 35 | 77 |
| `Q_total` | **405** | 447 |
| cost at `lambda_eff = 46.8615`, `T = 12 870` | **2.44259e8** | 2.69589e2 |

`batch_size=5` reproduces the official measurement exactly — `T_total = 12 870`,
`Q_total = 405`, cost `2.44259e8` against the ledger's `2.44259e8` — so the model is
now pinned to the verifier rather than to an assumption. The 10.4 % overstatement
that `STRUCTURAL_LEVERS_2026-12-09.md` attributed to `angle_qubits = QUBIT_CAP` was
in fact this: the cap only sets the *temporary* term, which is dominated by the
heuristic 287 anyway, while the persistent term was wrong by 42 qubits.

Consequence for ranking: with the corrected model the loader trade is

```
minimise over b:  (2 * toffoli(b) + 6 422) * (370 + 7b)
```

so a *narrower* family is worth roughly `7 / 405 = 1.7 %` of cost per column even if
its Toffoli count does not improve at all. That is why `brot` and `batch_size` must
be swept as separate knobs (`loader_frontier` now prices the `(brot, J)` plane with
this arithmetic).

## 3. What the sweep measures

`vqcc.angle_loader_sweep` prices four axes **together**, none of which had ever been
swept as a unit:

1. **dead-entry alignment** — rows whose decoded amplitude is `< 1e-13` are
   don't-cares; snapping them to the previous row removes row-to-row variation;
2. **batch width `b`** — the family is a chain over the shared word registers
   (`batch[k] ^ batch[k-1]`), so `b` changes both the circuit count and every delta;
3. **per-circuit workspace** — a wider circuit has fewer free qubits for the shared
   GF(2) basis monomials; `Q_total` is unaffected because the heuristic temporary
   term (287) dominates it;
4. **per-circuit seed** — the basis-monomial pool is a seeded greedy search.

Each candidate is *synthesised* (`synthesize_anf_table`, pure NumPy) rather than
assumed, and the module asserts that a plan's Toffoli count equals its emitted gate
count and that its qubit count equals its register layout — which is what lets it
predict a built circuit without `kickmix`. It therefore runs with **no competition
bundle and no Kaggle credentials**: the only input is the published archive's word
table. That is the property that makes it the one loader measurement that still runs
while `KAGGLE_API_TOKEN` is rejected (401 on every REST endpoint, see
`KAGGLE_AUTH_DIAG.md`).

## 4. Reproduction

```bash
# the corrected cost model reproduces the official incumbent
PYTHONPATH=src python - <<'PY'
from vqcc.dfth_cost import total_costs
c = total_costs(R=9, B=127, C=45, brot=7, angle_toffoli_per_pass=3224, batch_size=5)
print(c["T_total"], c["Q_total"], c["persistent_qubits"])   # 12870 405 118
PY

# price a family (no bundle, no kickmix)
PYTHONPATH=src python -m vqcc.angle_loader_sweep sweep \
    --npz artifacts/picked/submission.zip --brot 7 --shape 9,127,45 \
    --widths 75,25,15,11,7,5,3,2,1 --seeds 0,1 \
    --json-out artifacts/angle_loader_sweep.json \
    --md-out analysis/ANGLE_LOADER_SWEEP.md

# rebuild the priced family into a copy of the archive and verify it (needs the bundle)
PYTHONPATH=src python -m vqcc.angle_loader_sweep verify \
    --npz artifacts/picked/submission.zip \
    --plan artifacts/angle_loader_sweep.json \
    --out-zip artifacts/rebuilt_submission.zip
```

## 5. Results — the ANF lever is measured and closed

Run `48335003738` (`2026-12-09T15:20Z`, branch `arena/6e661fd9-…`), on the real
`1219 x 75` table of `arena-38c9c78a3a5d`, `brot = 7`, `(R, B, C) = (9, 127, 45)`,
`lambda_eff = 46.861528`. Full data:
`analysis/loader_runs/48335003738/angle_loader_sweep.json`.

| widths | circuits | Toffolis/pass | `T_total` | `Q_total` | GM |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **5 (incumbent width)** | 15 | **7 470** | 21 362 | 405 | 28.399 |
| 3 | 25 | 8 250 | 22 922 | 391 | 28.067 |
| 5 + dead-entry alignment | 15 | 8 450 | 23 322 | 405 | 27.580 |
| 7 | 11 | 8 789 | 24 000 | 419 | 27.010 |
| 2 | 38 | 9 348 | 25 118 | 384 | 27.389 |
| 1 | 75 | 12 150 | 30 722 | 377 | 25.768 |
| 11 / 15 / 25 / 75 | 7 / 5 / 3 / 1 | infeasible | — | — | — |
| **shipped family (official)** | 15 | **3 224** | **12 870** | **405** | **33.625** |

Three conclusions, each a measurement rather than an argument:

1. **The ANF compiler cannot beat the shipped loader.** Its best family at the
   incumbent width costs `7 470` Toffolis per pass against the shipped family's
   `3 224` — **2.32x worse**. The shipped family is the competition's
   reference-QROM construction (`angle_k_reference_circuit.build_angle_k_family`),
   which exists only inside the bundle, so it cannot be re-priced here; but its
   officially measured cost is the number to beat, and no ANF width, workspace or
   seed comes within a factor of two of it. The `50.1 %` of `T_total` that
   `STRUCTURAL_LEVERS` earmarked for ANF re-synthesis is **not** available through
   this compiler.
2. **Dead-entry alignment makes the loader worse** (`8 450` vs `7 470` at width 5).
   Smoothing rows does not reduce the GF(2) rank of the column functions; it can
   raise their algebraic degree. The sub-lever is closed in this direction.
3. **Narrower families are not worth their qubits.** Going from 5 to 3 columns
   saves 14 persistent qubits (`405 -> 391`, `1.7 %` of cost) but costs `+10.5 %`
   Toffolis. Width 5 is locally optimal among ANF families, and wider families are
   infeasible for this table.

The cost-model correction in §2 is *validated* by this run: the sweep independently
reproduces `Q_total = 405` at `batch_size = 5` for the shipped archive, which is
what the official verifier reports.

## 6. What this changes

The highest-ranked open lever in `STRUCTURAL_LEVERS_2026-12-09.md` was "ANGLE_k
loader re-synthesis: T_total −15.8 % = the whole record". It is now a **measured
negative** for every construction available offline. Reaching `35.60678` therefore
requires either a *new* loader construction (a different circuit family, not a
re-tuned ANF), or a lever outside `dfthcsos` — and the non-`dfthcsos` levers are
already closed or blocked (§7). That is consistent with
`RECORD_CEILING_PROOF_2026-12-08.md`, and it is the first time the loader question
has been settled by measurement rather than by pricing an assumed Toffoli count.

## 7. Status of the other levers (unchanged by this note)

| Lever | Status |
| :--- | :--- |
| `invsqrt` compact re-synthesis | closed — measured 22.7x worse |
| `dqi` decoder / qubit count | blocked (Clopper-Pearson floor, zero renumbering headroom) |
| `dfthcsos` `lambda_eff` refit | blocked (`E_gap` anti-correlated, 5e-9 slack) |
| recombination of public artifacts | closed (0.0001 GM spread) |
| **`ANGLE_k` loader re-synthesis** | **open — the only lever whose ceiling is the record** |
