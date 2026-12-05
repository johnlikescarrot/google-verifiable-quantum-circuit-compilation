# Prefix-fused DQI normalizer v2

Q892/static T394557. Saves141 static T, approximately46 mean T, against saved joint_all_v2. SHA256 0386132d5c4b2d1da44b918f0505630eb2bdb052783bb3e89a8a8a292ab04e8e.

Three full official salts PASS; A/C have0 errors, B has1 inherited value error and0 phase errors. Higher A/C cost373801072671.20746. Exact paired B replay and failing input are preserved. See results.json and PROVENANCE.md for complete figures and limits.

`tools/rebuild.py --base /path/to/joint_all_v2/dqi.kmb --out /tmp/fused.kmb --work /tmp/fused_rebuild` authenticates the base and all14 old regions, then copies all other source bytes unchanged. Requires Kickmix1.0.0. Local all-input composition certificates and their field/phase ledger are under proofs/. Detailed source/proof regeneration package: tools/audit_sources.tgz. Independent audit is pending; official verification is not a substitute for that audit.
