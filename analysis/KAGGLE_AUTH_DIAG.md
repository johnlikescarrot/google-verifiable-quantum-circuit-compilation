# Kaggle authentication diagnosis

- Generated (UTC): `2026-12-09T15:26:02Z`
- Token present: `True` (length `37`, prefix class `KGAT`)
- **Verdict: `both_transports_failed_token_or_network_problem`**

## Direct Bearer REST

| call | status | seconds |
| :--- | ---: | ---: |
| `competition_data_list` | `401` | `0.187` |
| `kernels_list` | `401` | `0.052` |
| `competition_metadata` | `401` | `0.06` |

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
