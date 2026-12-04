# Environment probe

Runner: Linux runnervm5g69j 7.0.0-1020-azure #21-Ubuntu SMP PREEMPT Tue Oct 27 22:34:38 UTC 2026 x86_64 GNU/Linux

## Presence of secrets (values never printed)

- `KAGGLE_USERNAME` set: NO
- `KAGGLE_KEY` set: NO

## kaggle cli
```
Kaggle API 1.6.17
```

## egress checks (http status codes)

```
https://www.kaggle.com -> 200
https://api.kaggle.com -> 404
https://storage.googleapis.com -> 400
https://pypi.org/simple/kaggle/ -> 200
https://github.com/quantumlib/Qualtran -> 200
```

## kaggle API auth test

```
401 - Unauthorized - Unauthenticated
---
Configuration values from /home/runner/.config/kaggle
- username: 
- path: None
- proxy: None
- competition: None
```

## competition files (requires accepted rules)

```
401 - Unauthorized - Unauthenticated
```
