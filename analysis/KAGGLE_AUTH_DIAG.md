# Kaggle authentication diagnosis

<<<<<<< HEAD
- Generated (UTC): `2026-12-09T14:41:09Z`
=======
- Generated (UTC): `2026-12-09T14:46:06Z`
>>>>>>> origin/main
- Token present: `True` (length `37`, prefix class `KGAT`)
- **Verdict: `both_transports_failed_token_or_network_problem`**

## Direct Bearer REST

| call | status | seconds |
| :--- | ---: | ---: |
<<<<<<< HEAD
| `competition_data_list` | `401` | `0.154` |
| `kernels_list` | `401` | `0.076` |
| `competition_metadata` | `401` | `0.071` |
=======
| `competition_data_list` | `401` | `0.128` |
| `kernels_list` | `401` | `0.046` |
| `competition_metadata` | `401` | `0.043` |
>>>>>>> origin/main

## Official `kaggle` SDK

- SDK version: `2.2.5`

| stage | result |
| :--- | :--- |
| `import` | `ok` |
| `construct` | `ok` |
| `authenticate` | `SystemExit: 1` |

```text
    ~~~~~~~~~~~~~~~~^^
  File "/opt/hostedtoolcache/Python/3.13.18/x64/lib/python3.13/site-packages/kaggle/api/kaggle_api_extended.py", line 1509, in authenticate
    exit(1)
    ~~~~^^^
  File "<frozen _sitebuiltins>", line 26, in __call__
SystemExit: 1
```
