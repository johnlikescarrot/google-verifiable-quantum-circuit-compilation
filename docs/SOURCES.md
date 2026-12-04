# Sources, licences and attribution

Every circuit in a submission must be traceable. This file lists exactly what we
use, who built it, and under which licence. Our own work is the pipeline, the
verification and the packaging.

## Official competition material (Apache-2.0, Google Quantum AI)

* `kickmix` simulator, the three verifiers, the sample submission and the
  `FeMoCo76o113e.fcidump` — redistributed verbatim in the public mirror
  `github.com/maxoubvd/google-quantum-ai` (commit `8b8630c`), fetched by
  `scripts/fetch_official_bundle.py` and checksummed in
  `data/comp_manifest.json`.  Also on PyPI as `kickmix` 1.0.0.
* Competition: *Google Quantum AI - Verifiable Quantum Circuit Compilation*,
  Khattar, Rubin, Gidney, Broughton, Low, Babbush, Sers, Horton, Cruz (2026),
  arXiv:2610.23832.

## Portfolio `v32.85306` (our verified submission)

Rebuilt **from source** by the public generator kit
`third_party/tonylica-32-85306-task-generators` (vendored in the maxoubvd
mirror), which is Apache-2.0 and credits the whole lineage in its own
`notices/` and `README.md`.  Our CI rebuild reproduces all 18 members
byte-identically (sha256 in `reports/gen_hashes.json`).

| member | original authors (first to last) | licence |
|---|---|---|
| `invsqrt.kmb` `68eb8c13` (39 Q) | Syed Asad Ali (generator line) → Team ThemBones (Danish Ali) → Geremie Yeo (divider rewrite, v50) → Tony Li (tonylica, carry schedule / local phase repair / v90 assembly) | Apache-2.0 |
| `dqi.kmb` `4b572141` (900 Q) | Syed Asad Ali → Team ThemBones → Atakan Aldemir, SomeJoint, James Day → Tony Li (Entangled Team) | Apache-2.0 |
| `dfthcsos/` 15 loaders + `submission.npz` | Syed Asad Ali → Team ThemBones (assembly table) → Almond Labs (six compiled replacement loaders, fitted `W`, `H2_I`, 409 word edits) → Tony Li (kit) | Apache-2.0 |

Verifier output for this exact set: `reports/gen_verify.json`
(invsqrt 61,696.23 · dqi 305,041,647,011.4 · dfthcsos 255,214,794.21 ·
geomean **32.85306**).

## Portfolio `v16` (fallback, used earlier in the session)

* From the GitHub **release** assets of `nasir26/vqcc-kaggle`
  (`submissions-2026-11-19`), which repackage public Apache-2.0 notebook
  outputs: invsqrt `a0c7a668` (evgendvorkin / maoxin123 / mizeroluckygall),
  dqi `940c4516` (evgendvorkin), chemistry `889999b0` (leotang09).
  Documented cost 28.20034; we build and re-verify it before use.

## Tools we wrote

`scripts/fetch_official_bundle.py`, `scripts/fetch_public_assets.py`,
`scripts/verify_submission.py`, `scripts/build_submission.py`,
`scripts/inspect_circuits.py`, `scripts/chem_surface.py`, the workflows and
docs.  No verifier, metric or kickmix source is modified anywhere: the official
files are used exactly as shipped.
