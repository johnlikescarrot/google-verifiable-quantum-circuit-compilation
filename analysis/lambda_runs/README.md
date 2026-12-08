# Lambda-frontier run logs

Actions run logs and artifacts are **not reliably retrievable** from this
repository (several thousand runs share it, and `gh run view --log` /
`gh run download` both return EOF). So
`.github/workflows/lambda_frontier_search.yml` commits every report, log and
verifier result here as `<UTC stamp>_<name>`:

| File | Content |
| :--- | :--- |
| `*_lambda_inputs.json` | which release was selected, where its `dfthcsos` member unpacked, ANGLE family size |
| `*_lambda_search.json` | `vqcc.frontier_search` report: base metrics, screened `H2_I` ladder, exact checks, feasible frontier |
| `*_lambda_refit.json` | `vqcc.lambda_refit` report: collapse-only candidates, shrink path, `first_passing_t` |
| `*_collapse_verify.json` | official verifier verdict on the staged collapse candidate |
| `*_lambda_search.log` / `*_lambda_refit.log` | full stdout/stderr, with the traceback when a step raised |

Reading order for a new run: the `.log` files first (they carry the traceback),
then `lambda_search.json`, then `collapse_verify.json`.

See `analysis/LAMBDA_FRONTIER_2026-12-08.md` (why `Lambda` is the lever) and
`analysis/LAMBDA_REFIT_2026-12-08.md` (the collapse/shrink decomposition).
