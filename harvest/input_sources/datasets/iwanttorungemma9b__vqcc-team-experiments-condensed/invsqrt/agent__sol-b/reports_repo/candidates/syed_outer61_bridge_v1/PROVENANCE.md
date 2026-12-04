# Syed outer 61-wire validation bridge

SHA-256 `e67995e9b1e4a20482c4820dfe49167feeab6c27f95437ac026a673f5dada734`. Built by out/tools/build_outer_width_stage3.py and build_outer_width_stage2.py from Syed Asad Ali's af846e54 Apache-2.0 public circuit (inherited yoyobar lineage), with Sol-B terminal HMR retiming and seven carry checkpoints.

Includes a diagonal AND-cone parity rewrite, streamed low product, deferred single-AND flag reload, one-AND late lookup-product reload, and four local arbitrary-input arithmetic identities. The fixed controlled-S decomposition uses three extra T gates, with KMX angles in half-turns. Every local basis/phase case is checked in custom_outer_cut_proofs.json; source builders and full-domain certificates are retained under out/analysis. Initial lookup and high-phase still use 62 wires. This is a Q62 bridge, not a complete Q61 circuit or an improvement claim. Official two-salt results pending.

Both official full-domain salts PASS; 27 remaining width peaks, all before boundary 18,785. Full-domain/all-874-outcome basis and 41-feature proofs, local phase identities, and expected cost are included. Expected C overhead +15.6249980926514 versus Syed hoist. This does not beat the saved cached team best.
