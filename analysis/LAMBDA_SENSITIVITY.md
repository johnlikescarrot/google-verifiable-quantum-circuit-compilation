# dfthcsos lambda_eff sensitivity (failed)

`ModuleNotFoundError: No module named 'kickmix'`

```
Traceback (most recent call last):
  File "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/src/vqcc/metric_sensitivity_cli.py", line 150, in main
    rep = analyse_dir(sub, args.verifiers)
  File "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/src/vqcc/metric_sensitivity_cli.py", line 93, in analyse_dir
    data = load_inputs(verifiers_dir, submission_dir)
  File "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/src/vqcc/metric_sensitivity_cli.py", line 49, in load_inputs
    verify = _import_verifier(verifiers_dir)
  File "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/src/vqcc/metric_sensitivity_cli.py", line 44, in _import_verifier
    return importlib.import_module("dfthcsos.verify")
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
  File "/opt/hostedtoolcache/Python/3.13.18/x64/lib/python3.13/importlib/__init__.py", line 88, in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<frozen importlib._bootstrap>", line 1404, in _gcd_import
  File "<frozen importlib._bootstrap>", line 1369, in _find_and_load
  File "<frozen importlib._bootstrap>", line 1340, in _find_and_load_unlocked
  File "<frozen importlib._bootstrap>", line 935, in _load_unlocked
  File "<frozen importlib._bootstrap_external>", line 1027, in exec_module
  File "<frozen importlib._bootstrap>", line 488, in _call_with_frames_removed
  File "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/downloads/competition/verifiers/dfthcsos/verify.py", line 98, in <module>
    from dfthcsos.scoreinfra.circuits import (  # noqa: E402
    ...<8 lines>...
    )
  File "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/downloads/competition/verifiers/dfthcsos/scoreinfra/circuits.py", line 52, in <module>
    import kickmix as km
ModuleNotFoundError: No module named 'kickmix'

```
