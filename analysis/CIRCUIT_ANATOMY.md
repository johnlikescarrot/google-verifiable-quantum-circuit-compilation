# Circuit Anatomy Report

render failed: `KeyError: 'num_bits'`

```
Traceback (most recent call last):
  File "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/src/vqcc/circuit_anatomy.py", line 513, in main
    md = render_markdown(report)
  File "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/src/vqcc/circuit_anatomy.py", line 452, in render_markdown
    lines.append(f"- `.kmb` v2: Q=`{k['num_qubits']}`, bits=`{k['num_bits']}`, "
                                                              ~^^^^^^^^^^^^
KeyError: 'num_bits'

```
