# Kaggle authentication diagnosis

- Generated (UTC): `2026-12-10T10:54:08Z`
- Token present: `True` (length `37`, prefix class `KGAT`)
- **Verdict: `both_transports_ok`**

## Direct Bearer REST

| call | status | seconds |
| :--- | ---: | ---: |
| `competition_data_list` | `200` | `0.183` |
| `kernels_list` | `200` | `1.365` |
| `competition_metadata` | `200` | `0.127` |

## Official `kaggle` SDK

- SDK version: `2.2.5`

| stage | result |
| :--- | :--- |
| `import` | `ok` |
| `construct` | `ok` |
| `authenticate` | `ok` |
| `probe_call` | `ok files=5` |
