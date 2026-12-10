# Kaggle authentication diagnosis

- Generated (UTC): `2026-12-10T09:42:11Z`
- Token present: `True` (length `37`, prefix class `KGAT`)
- **Verdict: `both_transports_ok`**

## Direct Bearer REST

| call | status | seconds |
| :--- | ---: | ---: |
| `competition_data_list` | `200` | `0.201` |
| `kernels_list` | `200` | `0.34` |
| `competition_metadata` | `200` | `0.108` |

## Official `kaggle` SDK

- SDK version: `2.2.5`

| stage | result |
| :--- | :--- |
| `import` | `ok` |
| `construct` | `ok` |
| `authenticate` | `ok` |
| `probe_call` | `ok files=5` |
