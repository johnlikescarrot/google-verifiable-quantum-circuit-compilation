# Kaggle API probe

- python: 3.11.18
- KAGGLE_USERNAME present: NO
- KAGGLE_KEY present: NO
- KAGGLE_KEY len: 0
- cwd: /home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation

## Environment variables matching credential-ish names

```
KAGGLE_KEY = <set, 0 chars>
KAGGLE_USERNAME = <set, 0 chars>
```

## kaggle package import FAILED
```
Traceback (most recent call last):
  File "/home/runner/work/google-verifiable-quantum-circuit-compilation/google-verifiable-quantum-circuit-compilation/scripts/probe_kaggle.py", line 46, in main
    import kaggle  # noqa: F401
    ^^^^^^^^^^^^^
  File "/opt/hostedtoolcache/Python/3.11.18/x64/lib/python3.11/site-packages/kaggle/__init__.py", line 3, in <module>
    from kaggle.api.kaggle_api_extended import KaggleApi
  File "/opt/hostedtoolcache/Python/3.11.18/x64/lib/python3.11/site-packages/kaggle/api/kaggle_api_extended.py", line 266, in <module>
    from ..models.upload_file import UploadFile
  File "/opt/hostedtoolcache/Python/3.11.18/x64/lib/python3.11/site-packages/kaggle/models/upload_file.py", line 22, in <module>
    import six
ModuleNotFoundError: No module named 'six'

```
