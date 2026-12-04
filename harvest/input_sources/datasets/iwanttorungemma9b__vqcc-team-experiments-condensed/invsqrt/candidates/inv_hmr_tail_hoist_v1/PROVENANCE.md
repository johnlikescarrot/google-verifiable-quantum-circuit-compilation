# Terminal-measurement tail retiming

Built from public input by `out/tools/build_hmr_tail_hoist.py`.
SHA-256: `c6e8dc357c417b0d33e3a293020794f5bb1113b196c8236eb5c71ce3a277e195`.

Move each unconditional HMR after its last non-target-only use, using a fresh
classical result. Replace later target X/CX/CCX gates with NEG/Z/CZ conditioned
on that result. Copy it to the original classical destination only at the
original HMR site. All original guards and scopes are preserved. The exact
Kraus identity `<m_X| X^F = (-1)^(m F) <m_X|` proves the rewrite for arbitrary
input states, every outcome, and every original classical branch. Structural
checks exclude every read of a measured target in the moved interval.

520 measurements retimed; 4 CCX instructions converted
to Clifford phase corrections. The 41 arbitrary rotations are unchanged.
This bridge retains the public Q62 interface. Official verification: both full-domain salts PASS (3,133,452 inputs each), costs 97,499.05995508186 and 97,499.08862569816. See verify_a.json and verify_b.json.
