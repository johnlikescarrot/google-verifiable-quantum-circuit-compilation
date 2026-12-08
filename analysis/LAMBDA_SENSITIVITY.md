# dfthcsos lambda_eff sensitivity (failed)

`TypeError: load_inputs() takes 1 positional argument but 2 were given`

```
Traceback (most recent call last):
  File "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/src/vqcc/metric_sensitivity_cli.py", line 170, in main
    rep = analyse_dir(sub, args.verifiers)
  File "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/src/vqcc/metric_sensitivity_cli.py", line 113, in analyse_dir
    data = load_inputs(verifiers_dir, submission_dir)
  File "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/src/vqcc/metric_sensitivity_cli.py", line 71, in load_inputs
    inputs = verify.load_inputs(str(dfdir), str(submission_dir))
TypeError: load_inputs() takes 1 positional argument but 2 were given

```
