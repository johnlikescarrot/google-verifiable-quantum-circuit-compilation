# DQI all14 syndrome-wire product-cache candidate

## Candidate

- Modal file: `/work/dqi-a/g15preflight/code/out/all14-knownconstants-inclusive/emitted/dqi.kmb` on the `vqcc-full` volume.
- Candidate SHA-256: `1e83190d341756757cd4f86689b3ed37c8ff40ad093fd1ff209ec5cbbfd962d5`.
- Q = 892; static Toffoli-like count = 395,631 (two below the verified all14 input at 395,633).
- Full official verifier passed at two salts, each at default 102,400 shots and `log2_delta=-128`; both had zero value errors and zero phase errors. Reports are `verify-default-salt-a.json` and `verify-default-salt-b.json`.

## Build provenance

- Starting KMB: `/inputs/all14_dqi.kmb` on the same Modal volume, SHA-256 `aef05fb437899b6841c190c4bb8b0542dc702dd4daa5fc6622b7a979d2ec4b7f` (the then-verified all14 best, Q=892, static T=395,633).
- The exact retained-product scanner was extended to permit syndrome wires as cache candidates only when its affine-vector analysis proves the wire is a constant and it has no quantum touch over the whole cache interval. Both selected caches are zero-valued, so emission adds no initialization X gates.
- Scanner options: 840 symbolic input syndrome qubits, 512 affine-vector words, `--include-input-caches`. It found 11 candidate intervals and selected two exact product chains, each saving one static Toffoli.
- Selected cache wires: q12 is exactly zero over idle interval [46,224,797, 46,823,418) and is used for product events 46,460,749 and 46,817,605; q16 is exactly zero over idle interval [46,224,802, 46,823,454) and is used for events 46,460,762 and 46,817,619. The scanner's complete plan, event data, and idle intervals remain under `/work/dqi-a/g15preflight/code/out/all14-knownconstants-inclusive/` on the volume.
- Native emission used the copied `dqi_chain_cache_emit_onecache.py`. KickMix load, Q/op/static-T consistency checks, and canonical KMB roundtrip all passed; the emitted SHA matched the canonical roundtrip.
- Scanner source SHA-256: `96287c8a9b0ef33e19831c8032b19a749875ba67f401101668654936ff9f5a58`.
- Emitter source SHA-256: `259a7bc1ca1f10bedc2bad4418183680f2014e9767716bdbea9c4758df0d9115`.
- Modal calls: scan `fc-01M6SNG1E9EEB18VW4A4A9T6MG`; emission `fc-01M6SNKX8ZWVNHXA15VQAPX32S`; full verifier salts A/B `fc-01M6SNNJG3SQV6DN8JKETRGPM7` / `fc-01M6SNT2R19VK8SZVSRJK8N8AA`.

## Verification results

- Salt `all14-knownconstant-a`: PASS, score 374,726,072,978.9551; mean T 395,346.11396484374; max T 395,631.
- Salt `all14-knownconstant-b`: PASS, score 374,726,092,028.3792; mean T 395,346.1340625; max T 395,631.
- Both used default full-size verifier settings and zero value/phase errors. Full JSON reports are included.
