# Harvest reports

Small JSON summaries produced by `vqcc.harvest` (GitHub Actions workflow
`.github/workflows/harvest_top10.yml`).

| File | Content |
| :--- | :--- |
| `harvest_report.json` | Per-kernel inventory of the top-scoring Kaggle code entries, downloaded artifact fingerprints (SHA-256, size, kickmix magic, npz shapes) and the consensus portfolio selection. |
| `selection.json` | The selected `invsqrt` / `dqi` / `dfthcsos` component set used to build `submission.zip`. |

Binary artifacts (`.kmb`, `.npz`, `.zip`) are deliberately **not** committed: they live in
`downloads/harvest/` on the Actions runner and in GitHub Releases.
