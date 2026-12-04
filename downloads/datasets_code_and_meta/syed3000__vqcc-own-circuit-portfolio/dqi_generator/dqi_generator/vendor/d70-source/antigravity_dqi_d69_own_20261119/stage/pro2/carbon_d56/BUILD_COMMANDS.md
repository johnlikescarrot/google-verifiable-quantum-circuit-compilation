<!-- Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research. -->

# Cumulative Stock V12 + Design 42 + Design 50 + Design 53 + Design 56 Upgrade Package (`--pivots 3` ONLY)

Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.

Targets Google Quantum AI's [Verifiable Quantum Circuit Compilation Benchmark II](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/overview/evaluation) ([Khattar et al., arXiv:2610.23832](https://arxiv.org/abs/2610.23832)).

## 1. Verify Package Checksums & Component `.kmb` Circuits Across `w = 0..35`

```bash
sha256sum -c SHA256SUMS
V12_ROOT=/path/to/v12 python3 -B src/check_design42_component.py
V12_ROOT=/path/to/v12 python3 -B src/check_design50_component.py
V12_ROOT=/path/to/v12 python3 -B src/check_design53_component.py
V12_ROOT=/path/to/v12 python3 -B src/check_design56_component.py
V12_ROOT=/path/to/v12 python3 -B src/run_all_checks.py
```

## 2. Rebuild Complete Whole-Decoder `dqi_v12_d42_d50_d53_d56.kmb` on Unmodified Stock V12 (`--pivots 3` ONLY)

Both requested builder fixes are included:
1. Uses unmodified stock V12's `native_stream.transfer(circuit, args.out, transfer_path, 'compress')`, `build_v9.memory()`, `build_v5.source_manifest()`, and `native_stream.write_receipt(args.receipt, receipt)`.
2. Design 37 (`--pivots 70`) is dropped completely; `--pivots 3` is enforced.

```bash
cp v12_seven_pivot_upgrade/subfield64_norm_upgrade.py /path/to/v12/research/v12_new/
cp v12_seven_pivot_upgrade/window_distributive_upgrade.py /path/to/v12/research/v12_new/
cp v12_seven_pivot_upgrade/zero_witness_norm_upgrade.py /path/to/v12/research/v12_new/
cp v12_seven_pivot_upgrade/design56_key_padding_window_upgrade.py /path/to/v12/research/v12_new/
cp v12_seven_pivot_upgrade/build_v12_d42_d50_d53_d56.py /path/to/v12/research/v12_new/
cd /path/to/v12

g++ -O2 -std=c++17 research/lead/reopen_affine_product_fusion.cpp -lz -o research/lead/reopen_affine_product_fusion
g++ -O2 -std=c++17 research/lead/reopen_weighted_product_fusion.cpp -lz -o research/lead/reopen_weighted_product_fusion

/usr/bin/python3.13 -B research/v12_new/build_v12_d42_d50_d53_d56.py \
    --pivots 3 --out work_d56/raw.kmb.gz --receipt work_d56/receipts/raw.build.json

/usr/bin/python3.13 -B research/v12_new/finish_with_checkpoint.py \
    --frozen-root . --raw work_d56/raw.kmb.gz \
    --target work_d56/dqi_v12_d42_d50_d53_d56.kmb \
    --work work_d56 --receipt-dir work_d56/receipts

sha256sum work_d56/dqi_v12_d42_d50_d53_d56.kmb
/usr/bin/python3.13 -B pkg/competition/verifiers/dqi/verify_submission_dqi.py work_d56/dqi_v12_d42_d50_d53_d56.kmb
```

## 3. Verified Whole-Decoder Checksums & Metrics (`Q = 890`, `0` Errors)

- `raw` uncompressed `.kmb` (`[M]`): `800,296,268` bytes, `raw_static_T = 367,057` (`-2,724` vs stock V12), `sha256 = f03e1bb019df99564cab552a96550ed804808900d654993548cc1aeebd08d78f` (`two_identical_builds = True`).
- `raw.kmb.gz` (`[M]`): `127,822,816` bytes, `sha256 = e08506179e99b957903e50498678af2f94f469856702b94fde0e3d95cb1bef1e`.
- `final` `dqi_v12_d42_d50_d53_d56.kmb` (`[M]`): `800,483,180` bytes, `102,057,419` instructions, `97,647` classical bits, `retention_saving_T = 128`, `fusion_saving_T = 0`, `postpass_static_T = 366,929` (`-2,500` vs stock V12; `-397` vs D42+D50+D53), `sha256 = 3c8585e9951561efae09fe25ff85ed55ffc89e34f3ff63237f7677baffd5ddd4`.
- Official `verify_submission_dqi.py` (`102,400` shots, default empty salt `""` `[M, fork]`): `status = PASS`, `mean_T = 366,058.74051757815`, `0` value / `0` phase errors, `reaction_depth = 48,532`, `DQI = 3.454120809893695e11`.
- Official `verify_submission_dqi.py` (`102,400` shots, `--salt wave19_salt_b` `[M, fork]`): `status = PASS`, `mean_T = 366,058.60704101564`, `0` value / `0` phase errors, `DQI = 3.454119550412303e11`.
