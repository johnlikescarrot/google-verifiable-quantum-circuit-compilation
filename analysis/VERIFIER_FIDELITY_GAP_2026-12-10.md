# Local verifier over-predicts Kaggle by 0.051 on the 2026-12-10 archives

Status: **open, and it invalidates the "local GM is a faithful forecast" claim**
that `analysis/GAP_TO_RECORD_2026-12-07.md` §1 relied on (`local 33.62502` vs
`Kaggle 33.62520`, a `2e-4` agreement).

## 1. Symptom

Four archives submitted on 2026-12-10 all scored the *same* Kaggle
`publicScore`, while the local multi-salt verifier predicted a *higher* number:

| Kaggle ref | Submitted (UTC) | Archive SHA-12 | Local `worst_salt_gm_score` | Kaggle `publicScore` | Delta |
| ---: | :--- | :--- | ---: | ---: | ---: |
| `59633109` | 2026-12-10T03:29:31Z | `ee58ebd46329` | 33.6251325343872 | **33.57394** | −0.05119 |
| `59634897` | 2026-12-10T04:26:45Z | (fixed-word loader sweep) | — | **33.57394** | — |
| `59636356` | 2026-12-10T05:14:33Z | `bd8b87975eeb` | 33.6251325343872 | **33.57394** | −0.05119 |
| `59636963` | 2026-12-10T05:32:06Z | (fixed-word loader sweep) | — | **33.57394** | — |

Incumbent, for contrast:

| `59526548` | 2026-12-08T04:27:30Z | `dec6310efcbc` | 33.62501924877879 | **33.62520** | +0.0002 |

So the *older* archive still scores best. The 2026-12-10 archives are
`0.05126` **worse** on Kaggle despite verifying `0.00011` **better** locally.

## 2. What that rules out

* It is not noise: the delta is `~250x` larger than the 2026-12-07 agreement and
  it reproduces across four independent submissions and two distinct archives.
* It is not the archive being rejected/malformed: Kaggle returned `complete` with
  a real score, not an error.
* It is therefore a **systematic difference between the local verifier
  configuration and Kaggle's evaluation** for these particular archives.

## 3. Most likely cause (to be confirmed, not yet proven)

`33.57394` is suspiciously stable — every 2026-12-10 archive lands on the same
value. That is the signature of one task being priced differently rather than
three tasks drifting independently. The two candidates:

1. **A salt- or shot-count-sensitive quantity.** The local Stage B salts are
   `''/private-1/private-2/private-3` plus reduced shot counts
   (`--stage-a-shots-x 64`, `--stage-a-dqi-shots 4096`, `--stage-a-dfth-shots 4`
   in `apex_submit.yml`). `dqi` cost carries `R(eps_+)`, which is a function of the
   shot count; a cost measured at 4096 shots is **not** on the leaderboard's
   102400-shot scale (`OFFICIAL_DQI_SHOTS` in `portfolio_search.py` already
   documents this). A 0.15% DQI cost error alone moves the GM by ~0.05.
2. **A gate that passes locally and fails on Kaggle**, causing Kaggle to fall back
   to a degraded circuit. The 2026-12-10 builds came from the *fixed-word DF-THC
   loader sweep*, i.e. a new `dfthcsos` family, which is the leg most likely to
   behave differently under Kaggle's private salt.

## 4. Immediate consequence for the pipeline

`submission_guard` is monotonic against `best_local_worst_salt_gm_score`, and the
local number is now known to be optimistic by up to `0.051`. A locally-better
archive can therefore be submitted and *lose* 0.05 — which is exactly what
happened four times today. Two changes are required before any further
submission:

1. **Never submit an archive whose local GM is within `0.06` of the incumbent's
   Kaggle score unless it is on a *different* circuit family and has a Kaggle
   measurement of its own.** The guard's `MIN_SUBMISSION_DELTA` of `0.005` is an
   order of magnitude too small relative to this error.
2. **Re-measure the incumbent and the challenger at the official shot counts**
   (`dqi_shots=102400`, no Stage-A shot reduction) before comparing them.

## 5. What this does *not* change

The record (`35.66331`) is still `1.06x` away in GM terms and needs a new circuit,
as `analysis/SESSION_2026-12-10_PROBE_AND_APEX.md` §6 says. This note adds a
second, independent reason the existing path cannot be trusted: the local signal
it optimises is biased. Today's four submissions used 4 of 5 daily slots and the
account's best confirmed score is still **33.62520** (ref `59526548`).
