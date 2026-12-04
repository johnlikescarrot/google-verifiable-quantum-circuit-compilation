# Mission: beat 35.26648 on Kaggle — *Google Quantum AI - Verifiable Quantum Circuit Compilation*

Competition: https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation
Target: `submission.zip` scoring **> 35.26648** (current public LB #1 = Entangled Team, 35.26648).

## Hard constraints discovered

| Constraint | Impact |
|---|---|
| Sandbox egress only to `github.com`, `codeload.github.com`, `api.github.com`, `registry.npmjs.org`, `pypi.org`, `files.pythonhosted.org` | **kaggle.com is unreachable from the dev sandbox.** All Kaggle I/O must happen inside GitHub Actions. |
| No Kaggle credentials in the sandbox | Kaggle username/key must arrive as a GitHub **Actions secret**. |
| `GH_TOKEN` is a fine-grained token (403 on Actions/Secrets APIs) | Workflows must be **`on: push` triggered**; results are committed back to the branch by the runner (also keeps everything inside this PR). |

## Architecture

```
sandbox ──push──> GitHub Actions runner ──kaggle API──> kaggle.com
                        │
                        └── commits artifacts back to arena/458094a2-... (appears in this PR)
```

## Phases

1. **Bootstrap / probe** (`probe.yml`): confirm runner egress to Kaggle, confirm
   `KAGGLE_USERNAME`/`KAGGLE_KEY` secrets work, confirm `kaggle` CLI version and
   whether the public dataset/notebook APIs can pull competition kernels.
2. **Harvest top 10** (`harvest.yml`): pull the 10 highest-scoring public kernels
   (notebook `.ipynb`, output data, logs, attached datasets) via
   `kaggle kernels pull/output` + `kaggle datasets download`, commit them under
   `kernels/top10/`.
3. **Ground-truth the metric**: vendor the competition metric
   (`kaggle.com/code/metric/google-quantum-ai-metric`) and the `kickmix` library so
   we can score locally inside CI instead of burning 45-min Kaggle scoring runs.
4. **Analyze** every harvested artifact; extract the best per-task circuits
   (`invsqrt`, `dqi`, `dfthcsos`) and identify which of the three tasks the top
   teams actually *win* on (score is the geometric mean of 3 ratios).
5. **Build** a candidate `submission.zip` that recombines the strongest components.
6. **Submit + iterate** (`submit.yml`) until the public score exceeds 35.26648.

## Scoring model (from competition overview)

```
Score = ( (cost_ref_invsqrt / cost_invsqrt)
        * (cost_ref_dqi     / cost_dqi)
        * (cost_ref_dft     / cost_dft) ) ^ (1/3)
```
- `invsqrt`: cost = Q × C, `C = Toffolis + T/4`
- `dqi`: cost = R(ε+) × Q² × T, `R(ε) = ln2 − ln(1/2 + 2ε)`
- `dfthcsos`: cost = λ_eff × T × Q, `λ_eff = E_gap(2Λ − E_gap)`; any ANGLE circuit wider than 128 qubits is rejected.
