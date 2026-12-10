# Kaggle authentication diagnosis

- Generated (UTC): `2026-12-10T03:14:39Z`
- Token present: `True` (length `37`, prefix class `KGAT`)
- **Verdict: `both_transports_ok`**

## Direct Bearer REST

| call | status | seconds |
| :--- | ---: | ---: |
| `competition_data_list` | `200` | `0.168` |
| `kernels_list` | `200` | `0.473` |
| `competition_metadata` | `200` | `0.095` |

## Official `kaggle` SDK

- SDK version: `2.2.5`

| stage | result |
| :--- | :--- |
| `import` | `ok` |
| `construct` | `ok` |
| `authenticate` | `ok` |
| `probe_call` | `ok files=5` |
