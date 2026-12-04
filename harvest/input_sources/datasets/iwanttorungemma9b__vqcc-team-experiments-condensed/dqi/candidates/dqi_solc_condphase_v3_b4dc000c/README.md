# Conditional phase v3 — pending official verification

Q892; staticT404889. Expected mean saving about223.6T versuscd71 (about177.6T beyond prefix_fused_v2). All14 complete group replacements are emitted and locally checked.

Rebuild without changing any saved artifact:

```
venv/bin/python out/candidates/conditional_phase_v3/tools/splice_conditional_phase_candidate.py --base out/candidates/joint_all_v2/dqi.kmb --out /tmp/conditional_phase_rebuilt.kmb --work /tmp/conditional_phase_rebuild
```

Optional `--base-kmx /path/to/authenticated-cd71.kmx` avoids re-exporting. The tool refuses existing output/work paths and checks base/source/core hashes.

Portable exact phase audit:

```
python out/candidates/conditional_phase_v3/tools/check_phase_literals.py --directory out/candidates/conditional_phase_v3/proofs/phases
```

The lead will run two full official salts. Until then this is a built, locally proved candidate, not READY.
