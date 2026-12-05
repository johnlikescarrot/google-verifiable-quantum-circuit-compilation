# Ozer V5 + Kirill v20 disjoint-hunk merge

## Candidate

- KMB: `modal:vqcc-full/work/pm-dqi/ozer_kirill_disjoint_fixed/code/out/ozer_kirill_on_team_best.kmb`
- SHA-256: `e8b717389cb9b7c0bf61751ae0791aee436f5759e7aaf32cce6fa354c43a1290`
- Size: 529,237,452 bytes (kept on the Modal volume to respect the 5 MB local artifact limit).
- Q=892; static T=395,552; KMX SHA-256 `be6cc4e1851277c7cc0cf1b2afaa694348ac4c34bf73db5c60b09cd23ae2e06f`.

## Construction and attribution

The pinned base is the team's Syed/ours symmetric merge KMB SHA-256 `36da4d7c101ad8ad984645b9fe8b46186d0678e697548c007a9ca95695047bf5` (Q=892, T=395,569). Public comparison inputs were Ozer V5 KMB SHA-256 `77bace9de69cc6023fb58eda1c58dc70cb0966e5d420c09c2afb12e2fb536b92` and Kirill Pi-Gauge v20 KMB SHA-256 `337cb0497b4d115fde006f770682a6013c819cbd2f583c070d9e4185cf4eb06e`, with the pinned public base KMX SHA-256 `7bf6bbca57ca8eb39244262f0e322e953dc2b8d453e81e4370bf7117324345ac`.

The corrected stream mapper first reconstructed all three supplied streams byte-exactly from the pinned base, then mapped public-base hunks through the team's prior edits using cumulative line shifts and checked exact 12-line before/after contexts. It imported Kirill hunks 3–53 (51 hunks) that were disjoint from the team stream. It rejected 17 conflicts (hunks 0–2 and 54–67), including all 14 Kirill measurement-order rewrites. No newly introduced measurement bits required remapping. The import reduced static T by 17 from the pinned 36da base. Detailed hunk positions, counts, and exact reconstruction checks are in `merge_report.json` and `map_and_build.py`.

Attribution: public transformation sources are Ozertuu's V5 notebook and Kirill Tym's Pi-Gauge v20 notebook; the splice and exact-context mapper were built for this experiment. No official verifier or reference data was modified.

## Official verification

The unmodified official verifier ran 102,400 shots per circuit at default and explicit paired seed 20261107, plus salts `pm-dqi-ozer-kirill-a` and `pm-dqi-ozer-kirill-b`. All five runs report PASS. On the paired seed, the candidate saved 16.952461 mean T (16,068,272.56 score) over the pinned 36da base. Default candidate mean T is 395,270.292461 with score 374,654,206,092.188 and 0 value / 0 phase errors. Salt A and B each have one value-error counter and zero phase errors, with official status PASS; use the paired JSONs for raw evidence. Reduced default and `pm-dqi-kirill-merge` checks also pass (4,096 shots each, zero errors).

The full KMB remains on Modal. The small verifier outputs, reproducible build/check scripts, and manifest are included here.


## Paired custom-salt replays against the pinned base

For each custom salt, I derived the candidate's official initial seed from its KMB SHA plus the salt string, then ran the unmodified 36da base with that explicit seed. The base and candidate therefore see identical sampled inputs and measurement outcomes.

- Salt A: both have 1 value error and 0 phase errors over 102,400 shots; paired mean-T saving 17.100498 and score saving 16,283,028.77.
- Salt B: both have 1 value error and 0 phase errors over 102,400 shots; paired mean-T saving 16.940557 and score saving 16,130,733.18.

These sparse sampled errors are inherited on both paired draws. Raw base JSONs and comparisons are in `official/paired_base_candidate_salt_a.json`, `official/paired_base_candidate_salt_b.json`, and `official/paired_custom_salt_comparisons.json`.
