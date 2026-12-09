# Competition-bundle cache poisoning — found, fixed, and verified (2026-12-09)

Three independent sessions on this repository dispatched verification-bearing
workflows on 2026-12-09 and all of them failed **before any measurement**. The
failure looked like a Kaggle problem. It is not: it is a cache-key problem in this
repository, and it has been silently cancelling work since the cache was
introduced.

## 1. The symptom

Three separate runs, three different workflows, the same shape:

| run | workflow | step that failed | downstream |
| :--- | :--- | :--- | :--- |
| `48322958997` | Wide Harvest | `Download competition essentials` | every verification step `skipped` |
| `48322476532` | DF-THC Feasibility | `Fetch competition essentials` | volume sweep ran, refits skipped |
| `48324635347` | Lambda Frontier Search | bundle fetch reported *present* | `FileNotFoundError: verifier sources not present under .../verifiers/dfthcsos` |

The third row is the diagnostic one: the step before it printed the bundle state

```json
{"verify_py": false, "fcidump": true, "fcidump_bytes": 128128348,
 "kickmix_so": true, "launch_dir": "..."}
```

i.e. **`kickmix.so` (3.2 MB) and the 128 MB FCIDUMP were on disk, and the 18
verifier source files were not.** That is a truncated cache tree, not a download
bug.

## 2. The two defects

### 2.1 A static cache key

Five workflows saved the bundle with `actions/cache/save@v4` under the static key
`competition-binaries-v1`:

```yaml
- name: Save competition binaries cache (always, so partial downloads resume)
  if: always()
  uses: actions/cache/save@v4
  with:
    key: competition-binaries-v1
```

`if: always()` plus a static key means **any** run — including one that was
cancelled, or one that died between two 100 MB file downloads — overwrites the
shared cache with whatever bytes it happened to have. GitHub caches are immutable
per key, but a *new* save under an existing key is created and then wins the
"most recent" tie, so the truncated tree becomes the tree every later job restores.
Nineteen workflows restore from that key.

### 2.2 A two-file completeness gate

The restore was then validated like this:

```python
need = not Path("downloads/competition/kickmix/kickmix.so").is_file()
need = need or not Path("downloads/competition/verifiers/dfthcsos/verify.py").is_file()
if not need:
    print("competition essentials already cached")
    raise SystemExit(0)
```

Two files out of an 18-file essential list
(`vqcc.kaggle_client.COMPETITION_ESSENTIAL_FILES`). A tree with `kickmix.so` and
`verify.py` but without `scoreinfra/reference.py` passes the gate, skips the
download, and then dies much later inside `lambda_frontier.load_reference_integrals`
with `FileNotFoundError`, or inside a verifier with `ModuleNotFoundError` — which
is why the failures looked unrelated to caching.

## 3. The fix

**New module `src/vqcc/comp_bundle.py`** (14 tests in
`tests/test_comp_bundle.py`):

* `status()` / `missing_essentials()` judge completeness against the **full**
  `COMPETITION_ESSENTIAL_FILES` list, and treat a zero-length file as missing.
* `complete_key()` is **content-addressed**: a SHA-256 over the size and bytes of
  every essential file, suffixed to `competition-bundle-complete-v2-`. A truncated
  tree therefore *cannot* produce the complete key.
* `save_key()` returns the complete key only when the tree is complete; a partial
  tree gets a run-unique diagnostic key (`competition-bundle-partial-<run>-<attempt>`)
  that no restore step ever asks for, so a partial save is inert.
* `assert` is a workflow gate (exit 1 when incomplete) and `save-key` writes
  `key=` / `status=` to `$GITHUB_OUTPUT` so the save step can be conditional.

**Workflows now do:**

```yaml
- uses: actions/cache/restore@v4
  with:
    key: competition-bundle-complete-v2-${{ hashFiles('src/vqcc/kaggle_client.py') }}-probe
    restore-keys: |
      competition-bundle-complete-v2-          # only complete trees match

- name: Ensure the competition bundle is complete (all essentials)
  run: |
    python -m vqcc.comp_bundle assert || download_the_missing_essentials
    python -m vqcc.comp_bundle assert || echo "::warning::…"   # never aborts the job

- name: Save competition bundle cache (complete key only)
  id: comp-cache-key
  run: python -m vqcc.comp_bundle save-key
- uses: actions/cache/save@v4
  if: always() && steps.comp-cache-key.outputs.status == 'complete'
  with:
    key: ${{ steps.comp-cache-key.outputs.key }}
```

Patched workflows: `arena_solve.yml`, `wide_harvest.yml`, `record_attempt.yml`,
`dfth_feasibility.yml`, `lambda_frontier_search.yml`. `dfth_feasibility` and
`lambda_frontier_search` additionally now *refuse to run acceptance tests on a
partial tree* instead of failing obscurely later.

A fresh key namespace (`competition-bundle-complete-v2-*`) is used deliberately:
it orphans the poisoned `competition-binaries-v1` entry so no job can restore it
again, without needing cache-deletion API permissions.

## 4. What this buys the session

This was the binding constraint on three stages at once:

* the **top-10 download** (`download_top10.yml`) failed at the essentials step for
  the same reason, and its full-bundle behaviour is `429`-prone on the shared
  token;
* the **loader sweep / feasibility** stage cannot run official acceptance tests
  without the verifier modules;
* the **Λ frontier** stage cannot even load reference integrals.

With the guard, a job restores a complete tree when one exists, downloads only the
missing essentials when one does not, and never writes a partial tree back under
the shared key. That removes the failure mode rather than retrying around it.

## 5. Reproduction

```bash
PYTHONPATH=src python -m pytest -q tests/test_comp_bundle.py      # 14 passed
PYTHONPATH=src python -m vqcc.comp_bundle json                    # current state
PYTHONPATH=src python -m vqcc.comp_bundle assert; echo $?         # 1 when partial
PYTHONPATH=src python3 -m pytest -q -m "not integration" tests/   # 491 passed
```
