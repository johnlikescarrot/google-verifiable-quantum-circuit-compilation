# dfthcsos lambda_eff sensitivity (failed)

`TypeError: reconstruct_u_vectors() missing 1 required positional argument: 'tree_edges'`

```
Traceback (most recent call last):
  File "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/src/vqcc/metric_sensitivity_cli.py", line 199, in main
    rep = analyse_dir(sub, args.verifiers)
  File "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/src/vqcc/metric_sensitivity_cli.py", line 143, in analyse_dir
    model, _u = build_model(data)
                ~~~~~~~~~~~^^^^^^
  File "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/src/vqcc/metric_sensitivity_cli.py", line 136, in build_model
    u = np.asarray(u_fn(inputs), dtype=np.float64)
                   ~~~~^^^^^^^^
TypeError: reconstruct_u_vectors() missing 1 required positional argument: 'tree_edges'

```
