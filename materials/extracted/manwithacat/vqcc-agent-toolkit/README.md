# VQCC agent toolkit

Open tools for the Kaggle competition *Google Quantum AI – Verifiable Quantum Circuit Compilation*, packaged so they
install offline in a Kaggle notebook. Apache-2.0. Written with AI assistance (Claude) under the owner's direction.
The official verifier is the only authority on a score; nothing here replaces it.

| File | What it is | Label | Source |
| --- | --- | --- | --- |
| `vqcc-tools-0.1.0/` | QHDL (agent circuit CLI), the identity registry (`docs/identities/`, `scripts/qhdl_identities.py`: 12 known rewrite identities with checked fixtures and detectors), dfthc-refit, loader checker, invsqrt evaluation service, DQI fast ranker, chemistry calculators, Asterios Panoras's kmsim | Beta (analysis, registry), Alpha (rewrites, detectors, chemistry searches) | github.com/manwithacat/vqcc-tools (main, cdb4cf4 plus a portability fix to `qhdl_identities.py`: the .kmb-to-text conversion uses $QHDL_KICKMIX_PYTHON or the current interpreter) |
| `kickmix-workbench-a5734ec/` | The kickmix fork's `tools/circuit-viewer`: the read-only circuit workbench, exact bilinear certificates, the viewer | Beta | github.com/manwithacat/kickmix-macos (main, a5734ec) |
| `stainless_steel_rat-0.2.0-py3-none-any.whl` | The Stainless Steel Rat 0.2.0: safe agent rewriting with receipts (`ssr.rat`; the local state cursor `ssr.cursor`) | Alpha (work in progress) | github.com/manwithacat/stainless-steel-rat |

Labels: **Release** = deterministic, versioned, tested, stable interface. **Beta** = deterministic and tested, but
the interface may change and there is no versioned release. **Alpha** = research code, work in progress.

Also attach, for the simulator and fast verification: `manwithacat/kickmix-fork-wheels`,
`manwithacat/kickmix-engine-wheels` (both Release) and the utility script `manwithacat/kickmix-tools`. The
notebook *VQCC agent toolkit tour* (manwithacat) runs one short cell per tool.

## In a notebook (internet off)

```python
import shutil, subprocess, sys, os
T = "/kaggle/input/vqcc-agent-toolkit"           # check the exact mount path with: !ls /kaggle/input
shutil.copytree(f"{T}/vqcc-tools-0.1.0", "/kaggle/working/vqcc-tools")             # copy: inputs are read-only
shutil.copytree(f"{T}/kickmix-workbench-a5734ec", "/kaggle/working/kickmix-workbench")
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-index", "--no-deps",
                f"{T}/stainless_steel_rat-0.2.0-py3-none-any.whl"], check=True)
os.environ["QHDL_WORK"] = "/kaggle/working/qhdl"
# QHDL:      python /kaggle/working/vqcc-tools/scripts/qhdl.py open -c <circuit.kmb>
# Workbench: python /kaggle/working/kickmix-workbench/tools/circuit-viewer/workbench.py summarize <circuit.kmb> --out r.json
# The Rat:   set SSR_INVSQRT_VERIFIER and SSR_ENGINE_PYTHON, then python -m ssr.rat --help
```

`SHA256SUMS` lists every file. The notebook *VQCC agent toolkit tour* (manwithacat) runs one cell per tool with these inputs attached.
