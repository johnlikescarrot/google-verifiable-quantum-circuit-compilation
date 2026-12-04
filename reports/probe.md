# Kaggle access probe

## Credentials (values never printed)

- `KAGGLE_USERNAME`: NO
- `KAGGLE_KEY`: NO
- `KAGGLE_API_TOKEN`: NO

## Unauthenticated / authenticated endpoint matrix

| endpoint | status | bytes | note |
|---|---|---|---|
| overview | 200 | 4000 | html |
| code_tab | 200 | 4000 | html |
| leaderboard | 200 | 4000 | html |
| api_v1_kernels_list | 200 | 4000 | html |
| api_v1_comp_files | 401 | 40 |  |
| api_v1_lb | 401 | 40 |  |
| api_i_kernels | 200 | 4000 | html |

### `kaggle --version` (rc=1)
```
Traceback (most recent call last):
  File "/opt/hostedtoolcache/Python/3.11.18/x64/bin/kaggle", line 3, in <module>
    from kaggle.cli import main
  File "/opt/hostedtoolcache/Python/3.11.18/x64/lib/python3.11/site-packages/kaggle/__init__.py", line 3, in <module>
    from kaggle.api.kaggle_api_extended import KaggleApi
  File "/opt/hostedtoolcache/Python/3.11.18/x64/lib/python3.11/site-packages/kaggle/api/kaggle_api_extended.py", line 266, in <module>
    from ..models.upload_file import UploadFile
  File "/opt/hostedtoolcache/Python/3.11.18/x64/lib/python3.11/site-packages/kaggle/models/upload_file.py", line 22, in <module>
    import six
ModuleNotFoundError: No module named 'six'

```

### `kaggle kernels list --competition google-verifiable-quantum-circuit-compilation -s  --page-size 20` (rc=1)
```
Traceback (most recent call last):
  File "/opt/hostedtoolcache/Python/3.11.18/x64/bin/kaggle", line 3, in <module>
    from kaggle.cli import main
  File "/opt/hostedtoolcache/Python/3.11.18/x64/lib/python3.11/site-packages/kaggle/__init__.py", line 3, in <module>
    from kaggle.api.kaggle_api_extended import KaggleApi
  File "/opt/hostedtoolcache/Python/3.11.18/x64/lib/python3.11/site-packages/kaggle/api/kaggle_api_extended.py", line 266, in <module>
    from ..models.upload_file import UploadFile
  File "/opt/hostedtoolcache/Python/3.11.18/x64/lib/python3.11/site-packages/kaggle/models/upload_file.py", line 22, in <module>
    import six
ModuleNotFoundError: No module named 'six'

```

### `kaggle competitions files -c google-verifiable-quantum-circuit-compilation` (rc=1)
```
Traceback (most recent call last):
  File "/opt/hostedtoolcache/Python/3.11.18/x64/bin/kaggle", line 3, in <module>
    from kaggle.cli import main
  File "/opt/hostedtoolcache/Python/3.11.18/x64/lib/python3.11/site-packages/kaggle/__init__.py", line 3, in <module>
    from kaggle.api.kaggle_api_extended import KaggleApi
  File "/opt/hostedtoolcache/Python/3.11.18/x64/lib/python3.11/site-packages/kaggle/api/kaggle_api_extended.py", line 266, in <module>
    from ..models.upload_file import UploadFile
  File "/opt/hostedtoolcache/Python/3.11.18/x64/lib/python3.11/site-packages/kaggle/models/upload_file.py", line 22, in <module>
    import six
ModuleNotFoundError: No module named 'six'

```

### `kaggle competitions submissions -c google-verifiable-quantum-circuit-compilation` (rc=1)
```
Traceback (most recent call last):
  File "/opt/hostedtoolcache/Python/3.11.18/x64/bin/kaggle", line 3, in <module>
    from kaggle.cli import main
  File "/opt/hostedtoolcache/Python/3.11.18/x64/lib/python3.11/site-packages/kaggle/__init__.py", line 3, in <module>
    from kaggle.api.kaggle_api_extended import KaggleApi
  File "/opt/hostedtoolcache/Python/3.11.18/x64/lib/python3.11/site-packages/kaggle/api/kaggle_api_extended.py", line 266, in <module>
    from ..models.upload_file import UploadFile
  File "/opt/hostedtoolcache/Python/3.11.18/x64/lib/python3.11/site-packages/kaggle/models/upload_file.py", line 22, in <module>
    import six
ModuleNotFoundError: No module named 'six'

```
