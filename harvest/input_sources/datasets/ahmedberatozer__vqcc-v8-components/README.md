# VQCC v8 components: Bézout–Schur DQI decoder and 8-bit (4, 255, 128) chemistry

These are the circuits that version 8 of the notebook
[Quantum AI - DF-THC Group Compression](https://www.kaggle.com/code/ahmedberatozer/quantum-ai-df-thc-group-compression)
adds for the Google Quantum AI Verifiable Quantum Circuit Compilation competition. The notebook finds every file by
its SHA-256 and runs the unmodified official verifiers on them.

## `dqi.kmb.xz`

- 883 qubits.
- Mean 519,152 Toffolis.
- The notebook unpacks it with Python's `lzma`.

The decoder is jday96314's continued-fraction Schur decoder in alex chilton's 883-qubit build. Its amplitude conversion
is replaced by the central Bézout transform of mrmeows' round17 decoder, and the classical mask projection is added.
`DQI_NOTICE.md` gives the full provenance and credits.

Official verifier, salt `notebook-verification`:
- PASS, with 2 value and 0 phase errors in 102,400 shots.
- R = 1.2014.
- Cost 4.8629e+11, ratio **50.26**.
- Circuit SHA-256 `569863ae0fafd5f94fe91b498ec67ed0a4d96b826ced31cb0ff57c7fe6c063cb`.

## `dfthcsos/`

A complete submission folder: `submission.npz` plus 19 8-bit ANGLE circuits for the factorization
(R, B, C) = (4, 255, 128), with J = 4 (1096 angle rows).

Official verifier:
- PASS.
- λ_eff 47.482.
- error₁ 18.91 mHa, error₂ 19.997 mHa.
- T 21,627, Q 421.
- Cost 4.3232e+08, ratio **7.762**.

The full verifier record is in `chem_verify.json`.

### Why B ≤ 255

Below 256 vectors per group, the official cost model drops one bit from its state-preparation words. That moves the
model to a smaller workspace, and each angle circuit gets a smaller high-address cache:

- Q goes from 440 to 421.
- T goes from 23,692 to 21,627.

The difficulty is accuracy at 8 bits: earlier public attempts at B = 255 stalled near 48 mHa.

### How the factorization was made

We started from mrmeows' public (4, 303, 128) dictionary.

1. **Prune and refit.** We pruned it to B = 255 and refit angles and weights continuously with a D penalty.
2. **Progressive quantization with a very fine start.** We froze the most sensitive 8-bit words first, in steps of
   0.05 %, 0.1 %, 0.25 %, … of all words. After each step an Adam refit of the free angles and weights absorbed the
   rounding.
3. **Local sweep.** A one-word sweep with weight refit brought the 8-bit error₂ below 20 mHa.
4. **Offset optimizer and λ loop.** A new offset-only λ optimizer took λ_eff from 58.5 to 49.3 before any refit.
   Three rounds of joint refit, column gauge and the offset optimizer followed.
5. **One-body words and circuits.** We wrote new one-body words with mrmeows' `refresh_one_body8.py` and compiled the
   ANGLE circuits with mrmeows' exact lookup emitter, at 252 Toffolis per circuit.

The scripts are in `src/chem/`. They are research code, kept as used.

## Credits

- **DQI:** jday96314 (decoder), alex chilton (883-qubit build), and mrmeows' round17 (Apache-2.0). Round17 builds on
  Dmitrii Gluzdov's round12, SomeJoint / Agniv Banerjee, ViberTeam, manwithacat and Phuc Thai. See `DQI_NOTICE.md`.
- **Chemistry:**
  - mrmeows' 8-bit factorization lineage, ANGLE compiler and one-body tool (Apache-2.0).
  - marculera's four-address loaders.
  - kozykappa's joint refine code.
  - Our pruning, quantization, offset and gauge loop.

Our own parts are released under Apache-2.0.
