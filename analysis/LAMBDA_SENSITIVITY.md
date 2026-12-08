# dfthcsos lambda_eff sensitivity (failed)

`AttributeError: 'SubmissionInputs' object has no attribute 'h2_i'`

```
Traceback (most recent call last):
  File "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/src/vqcc/metric_sensitivity_cli.py", line 186, in main
    rep = analyse_dir(sub, args.verifiers)
  File "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/src/vqcc/metric_sensitivity_cli.py", line 129, in analyse_dir
    data = load_inputs(verifiers_dir, submission_dir)
  File "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/src/vqcc/metric_sensitivity_cli.py", line 84, in load_inputs
    h2 = np.asarray(inputs.h2_i, dtype=np.float64)
                    ^^^^^^^^^^^
AttributeError: 'SubmissionInputs' object has no attribute 'h2_i'

```
