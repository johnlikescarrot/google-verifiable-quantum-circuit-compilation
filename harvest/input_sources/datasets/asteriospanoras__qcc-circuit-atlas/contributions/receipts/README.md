# Official-verifier receipts of our public notebook versions

One JSON per public version that wrote a submission: the SHA-256 of every file of the submission and the full output
of the three unchanged official verifiers (`invsqrt/verify_submission_invsqrt.py`, `dqi/verify_submission_dqi.py`,
`dfthcsos/verify.py`), as written by the notebook (`receipt.json` in its output). The receipt id (our run label) is the
value used in the `verified_receipts` columns of `circuits.csv` and `families.csv`.

| Receipt | Notebook | Version | Output downloaded (UTC) | Submitted by us | invsqrt / DQI / chem npz | GM of the three scores |
|---|---|---:|---|---|---|---:|
| `out8` | [lb-25-367-verified-portfolio-dqi-readout-fix](https://www.kaggle.com/code/asteriospanoras/lb-25-367-verified-portfolio-dqi-readout-fix) | 1 | 2026-11-11 14:57 | yes | `6c6a734d` `245527f6` `8afd4c67` | 25.32855 |
| `out21` | [lb-25-367-verified-portfolio-dqi-readout-fix](https://www.kaggle.com/code/asteriospanoras/lb-25-367-verified-portfolio-dqi-readout-fix) | 4 | 2026-11-11 20:58 | unknown | `9c708f7b` `eae396ba` `f21b8a87` | 25.39570 |
| `out23` | [lb-25-367-verified-portfolio-dqi-readout-fix](https://www.kaggle.com/code/asteriospanoras/lb-25-367-verified-portfolio-dqi-readout-fix) | 5 | 2026-11-12 07:43 | yes | `9c708f7b` `eae396ba` `e9cffb84` | 25.40483 |
| `out27` | [qcc-27-30-public-frontier-free-cz-fix-in-invsq](https://www.kaggle.com/code/asteriospanoras/qcc-27-30-public-frontier-free-cz-fix-in-invsq) | 1 | 2026-11-12 16:23 | yes | `9c708f7b` `4c81b726` `e9cffb84` | 25.44954 |
| `out29` | [qcc-27-30-public-frontier-free-cz-fix-in-invsq](https://www.kaggle.com/code/asteriospanoras/qcc-27-30-public-frontier-free-cz-fix-in-invsq) | 2 | 2026-11-12 17:01 | no | `9c708f7b` `5778cdd5` `e9cffb84` | 25.44957 |
| `out33` | [qcc-27-30-public-frontier-free-cz-fix-in-invsq](https://www.kaggle.com/code/asteriospanoras/qcc-27-30-public-frontier-free-cz-fix-in-invsq) | 5 | 2026-11-14 07:47 | yes | `e46d90c3` `821bf8d1` `2f0cb894` | 27.30241 |
| `out30` | [qcc-27-30-public-frontier-free-cz-fix-in-invsq](https://www.kaggle.com/code/asteriospanoras/qcc-27-30-public-frontier-free-cz-fix-in-invsq) | 3 | 2026-11-12 17:48 | no | `9c708f7b` `5778cdd5` `e9cffb84` | 25.44957 |
| `out34` | [qcc-27-30-public-frontier-free-cz-fix-in-invsq](https://www.kaggle.com/code/asteriospanoras/qcc-27-30-public-frontier-free-cz-fix-in-invsq) | 6 | 2026-11-14 08:03 | no | `e46d90c3` `821bf8d1` `2f0cb894` | 27.30241 |
| `out35` | [qcc-27-30-what-works-what-fails-and-why](https://www.kaggle.com/code/asteriospanoras/qcc-27-30-what-works-what-fails-and-why) | 7 | 2026-11-14 08:34 | yes | `e46d90c3` `821bf8d1` `2f0cb894` | 27.30241 |
| `out36` | [qcc-27-30-what-works-what-fails-and-why](https://www.kaggle.com/code/asteriospanoras/qcc-27-30-what-works-what-fails-and-why) | 8 | 2026-11-14 09:16 | no | `e46d90c3` `821bf8d1` `2f0cb894` | 27.30241 |
| `out38` | [qcc-27-30-what-works-what-fails-and-why](https://www.kaggle.com/code/asteriospanoras/qcc-27-30-what-works-what-fails-and-why) | unknown | 2026-11-14 12:47 | unknown | `e46d90c3` `821bf8d1` `2913ca13` | 27.30670 |
| `out37` | [qcc-27-3122-frontier-finer-chemistry-refit](https://www.kaggle.com/code/asteriospanoras/qcc-27-3122-frontier-finer-chemistry-refit) | 2 | 2026-11-14 12:28 | yes | `e46d90c3` `821bf8d1` `2913ca13` | 27.30670 |
| `out39` | [qcc-27-3122-frontier-finer-chemistry-refit](https://www.kaggle.com/code/asteriospanoras/qcc-27-3122-frontier-finer-chemistry-refit) | 4 | 2026-11-14 14:23 | no | `e46d90c3` `821bf8d1` `54bc3e71` | 27.30684 |
| `out40` | [qcc-27-3122-frontier-finer-chemistry-refit](https://www.kaggle.com/code/asteriospanoras/qcc-27-3122-frontier-finer-chemistry-refit) | 5 | 2026-11-14 18:59 | yes | `1ba197b0` `821bf8d1` `5a753866` | 27.31219 |

GM is the geometric mean of REF/score over the three tasks with the competition's reference costs; the leaderboard
uses its own salt and draw, so a board score can differ (DQI failures are random). "unknown": we did not record whether
that version was submitted. Version numbers are from our run log.
