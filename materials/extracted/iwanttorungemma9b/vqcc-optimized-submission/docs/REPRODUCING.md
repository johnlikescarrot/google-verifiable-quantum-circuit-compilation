# Reproducing the submission

Everything runs from the bundle root. Requirements: **Linux x86_64**,
**Python 3.13** (`kickmix/kickmix.so` is a CPython 3.13 extension module),
`numpy`, `scipy`.

```bash
source ./env.sh    # sets PYTHONPATH + $PYTHON_BIN (Python 3.13)
```

All commands below use `"$PYTHON_BIN"` in place of `python3`.

## 1. Unit tests (seconds)

```bash
"$PYTHON_BIN" builders/test_gf_primitives.py
# exhaustive GF(2^12)/GF(2^6)/GF(2^3) multiply + inverse checks;
# expected tail: "ALL PASS" (inv6=25, inv12=79, mul=54, ctrl-mul=66 Toffolis)

"$PYTHON_BIN" builders/model_direct.py
# classical fixed-point model of the invsqrt design; all 2^16 inputs exact
```

## 2. Rebuild the circuits

```bash
# I. Inverse square root  (writes ./invsqrt.kmb by default; ~1 min)
"$PYTHON_BIN" builders/build_invsqrt2.py submission/invsqrt.kmb

# II. DQI  (large build: ~800 MB output, several minutes, several GB RAM)
"$PYTHON_BIN" -c "import sys; sys.path[:0]=['builders','verifiers']; \
from build_dqi import build_reference_circuit; \
build_reference_circuit(4095, 70, 12).to_file('submission/dqi.kmb', format='kmb')"

# III. DFTHC-SOS circuits are data products of the factorization in
# dfthc_source/ (see dfthc_source/BEST.md); the shipped .kmb files are final.
```

## 3. Verify with the official verifiers

```bash
# I. (salt must match verification/inv_verify_v2.json to reproduce exactly)
"$PYTHON_BIN" verifiers/invsqrt/verify_submission_invsqrt.py submission/invsqrt.kmb --salt u-ai-006

# II. full run: 102,400 shots (matches verification/dqi_verify_v6.json)
"$PYTHON_BIN" verifiers/dqi/verify_submission_dqi.py submission/dqi.kmb --salt dqi-v6-full

# III.
"$PYTHON_BIN" verifiers/dfthcsos/verify.py submission/dfthcsos
```

Expected: `"status": "PASS"` with zero value/phase errors and the scores in
the top-level `README.md`. Recorded outputs of exactly these runs are in
`verification/`.

Small-parameter DQI cross-checks (fast, exhaustive error patterns):

```bash
"$PYTHON_BIN" builders/test_dqi.py   # (m=63, n=10) and (m=255, n=20) decoders
```

## 4. Integrity check

```bash
sha256sum -c MANIFEST.sha256
```

## Notes

- Verifier shot counts/salts are parameters, not part of the circuits; any
  salt verifies the same circuit, with seeds derived from the circuit hash.
  Note: the DQI verifier's reported `score` includes a shot-dependent
  repetition factor, so low-shot runs report a higher score for the same
  circuit (e.g. `verification/dqi_verify_v6_salt2.json`, 10,240 shots). The
  headline score is the 102,400-shot run (`dqi_verify_v6.json`). PASS/FAIL
  and the error counts are shot-count independent in kind.
- The DQI build is deterministic: rebuilding produces a byte-identical
  `dqi.kmb` (check against `MANIFEST.sha256`).
- `verifiers/` and `kickmix/` are the competition's own tools (Apache-2.0),
  included so the bundle verifies standalone.
