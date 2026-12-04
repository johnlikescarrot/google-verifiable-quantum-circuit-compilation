# Quantum Voodoo generator changes

Changes we made to published generators, as unified diffs against the files as published. Each is applied to an
otherwise byte-exact rebuild of the published generator.

## invsqrt_lend29.patch (2026-11-20)

Applies to Danish Ali / team ThemBones' invsqrt generator (Apache-2.0,
https://www.kaggle.com/datasets/danishlynxthembones/vqcc-thembones-milestone-generators, version 2), which is a fork
of Syed Asad Ali's Apache-2.0 generator; paths are relative to the generator's `ws/invsqrt_fc/s18/` folder.

- `srcM/invsqrt_fc2_patch_h1c.py`: the guard-wire lend ("x0g") also runs for rows with no auxiliary carry-in wire, for
  the block indices listed in the new config key `h1c.x0g_noaux`; such rows record guard-only AUX entries.
- `srcM/invsqrt_fc_s8m3.py`: guard-only AUX entries carry no wire, so they are not counted as live.
- `cfg/cfg_M.json`: `"x0g_noaux": [29]`.

Effect: block 29's undo runs with 8 clean wires instead of 7, -0.5 Toffolis a shot, 39 qubits unchanged. Rebuilt with
ThemBones' own build script (`f9_i1_stack.sh q18 dq18c`); its all-input check passes (phase identical on every input).
Output `50f0140e0b6f…`, local official verifier PASS 63,035.53 (was 63,055.04). The idea is Almond Labs' (LEND29,
https://www.kaggle.com/code/almondlabs/almond-labs-qcc-31-69054-demonstrable-advantage); this generator-level
implementation is ours (Apache-2.0).
