# Temporal Clifford phase synthesis

A research extension to SOL Quantum Optimizer. The current instance targets the conditional majority-phase gadget in maoxin123's 37-qubit InVSQRT circuit. It replaces four conditional T gates with three conditional T gates and Clifford corrections, with no change to the number of qubits, Toffolis, or arbitrary rotations. The method lifts GF(2) dependencies to arithmetic modulo 4, then searches the quotient of the available Clifford phases for a single controlled-S predicate.

## Reproduction

Use Python 3.13, NumPy, kickmix 0.3.1, and the original competition InVSQRT verifier. In this directory, supply the source `inv.kmb` (SHA256 `75e43352b4cd54be129ed9da9ca8fe68feb7f54da0c2cead086e9b237148f228`). Extract it from the original public portfolio; the source circuit is not bundled.

```bash
python -c "import kickmix; from pathlib import Path; Path('inv.kmx').write_text(str(kickmix.Circuit.from_file('inv.kmb')))"
python t_three.py 29000
python t_emit.py
python t_three_check.py
python t_full_check.py
# Put the official verifiers/invsqrt directory on PYTHONPATH.
python t_native.py
python t_official.py
```

The supplied certificate `t_three_candidate.json` can be used directly by `t_emit.py`. The resulting canonical circuit SHA256 is `b08370f271ba8f17457f4704cd46d8f9a71310a094af8bb0ee16a62b01f0e48b`. The paired official verifier at one shot per legal input returned PASS (3,133,452 shots per circuit); cost 60,773.961706171795 -> 60,769.332836079. Full-domain bitset comparison used one zero-outcome and three randomized-outcome models. This is not a proof for all possible measurement outcomes; the default 64 shots/input verifier remains a separate validation. The instance-specific indices must not be reused on a different circuit without deriving a fresh certificate.

## Attribution

The source circuit is maoxin123's InVSQRT, built on earlier public circuit work. Temporal modulo-4 search and replacement code are developed for evgendvorkin's Quantum Circuit Atlas. The bitset simulator `qhdl_bitsim.py` is from James Barlow's vqcc-tools (Apache-2.0); original license and notice are included unmodified. Kickmix and the official verifier are not bundled.
