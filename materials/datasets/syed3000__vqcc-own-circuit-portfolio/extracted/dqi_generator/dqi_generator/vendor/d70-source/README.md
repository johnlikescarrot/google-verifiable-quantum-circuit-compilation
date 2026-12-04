Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.

# Source of the Stack-100 DQI circuit (d70_laneB_v2)

Bundled 20 Nov 2026. This is the generator chain that built the DQI member of Stack-100 (public 28.59577).

## The circuit it builds

- `d70_laneB_v2.kmb`, sha256 `a31716fa3d8966fa3f44a852cabd7b4cc112cd7991ed5b6c4e9ff1df8b5f9fe2`, 828,975,592 bytes.
- Q 890, static T 359,597, mean T 356,981.35.
- Score 336,846,680,455.82 on salt 1 (kme); default salt 336,846,688,159.41, 0 value / 0 phase errors on all 4 salts.
- 19 paired draws against D68: 0 added failures, mean gain 5,227 T [M `dqi_laneB_middle_arch/results/d70_laneB_v2_summary.json`].
- The circuit itself is not included (791 MB). Rebuild it, or ask for the file.

## Layout

- `dqi_laneB_middle_arch/`: the d70 lane.
  - Driver: `src/build_and_verify_d70_v2.py`.
  - Builder: `src/d70_laneB_builder.py`, with the upgrades in `src/d70_laneB_upgrades.py`.
  - Notes: `NOTES.md` and `LEDGER.md`.
  - Receipts: `results/*.json` and `results/verify_d70_v2/` (all 4 salts plus the paired check).
  - `work_d70_v2/`: the finish receipts.
  - `build_and_verify_d70_v3.py` and its receipts are AG's reserve v3 (d26fd057, about 336.82B). v3 is not in Stack-100.
- `antigravity_dqi_d69_own_20261119/`: the D69 workspace the d70 builder imports.
  - `src/`: `mac_run.py` (a Mac runner that loads the Darwin kickmix .so), `mac_finish_d69.py` (finish_v12 plus the measure-first post-pass), and the d69 builders.
  - `mac_tools/` and `p4_base/` (the D68/P4 kit and `paired_gate.py`).
  - `stage/`: the Pro 2 submitted runtime with the `dqi_source` v12 tree, plus the Carbon D63/D68 sources, kit and merges.
  - `results_receipts/`: text and json receipts only.
- `kme.sh.reference`: our Rust verifier wrapper, which the driver calls for the 4-salt check.

## Build chain (as the driver runs it)

1. `d70_laneB_builder.py` (run through `mac_run.py`) emits the raw native circuit `d70_laneB_v2_raw.kmb.gz`.
2. `mac_finish_d69.py` runs finish_v12 and the measure-first post-pass, which gives `d70_laneB_v2.kmb`.
3. `tools/kme.sh dqi <kmb> --salt S` on 4 salts, then `p4_base/paired_gate.py prepare/compare` for 19 paired draws
   against the D68 reference.

## Before running

- **Absolute paths:** the scripts use paths under `/Users/asad.ali/Quantum-Kaggle/research/...` and the venv
  `/Users/asad.ali/Quantum-Kaggle/.venv`. If you run from this copy, point `D69_WS` and the other constants at the
  copied folders.
- **Paired check only:** the D68 reference (`dqi_merge_d68_20261118/results/d68/dqi_merged_d68.kmb.gz`) and the
  read-only P4 results (`dqi_p4_verify_20261118/results`) are used only by the paired check. Neither is included.
- **Lineage:** our own DQI line. It runs from Pro 2's v12/v6 decoder source, through the Carbon D63/D68 merges and
  P4, to D69 and then d70 lane B (`p4_base/README.md`, `NOTES.md`).
