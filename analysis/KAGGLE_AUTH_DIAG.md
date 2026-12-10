# Kaggle authentication diagnosis

- Generated (UTC): `2026-12-10T09:51:54Z`
- Token present: `True` (length `37`, prefix class `KGAT`)
- **Verdict: `both_transports_ok`**

## Direct Bearer REST

| call | status | seconds |
| :--- | ---: | ---: |
| `competition_data_list` | `200` | `0.133` |
| `kernels_list` | `200` | `0.373` |
| `competition_metadata` | `200` | `0.074` |

## Official `kaggle` SDK

- SDK version: `2.2.5`

| stage | result |
| :--- | :--- |
| `import` | `ok` |
| `construct` | `ok` |
| `authenticate` | `ok` |
| `probe_call` | `ok files=5` |
