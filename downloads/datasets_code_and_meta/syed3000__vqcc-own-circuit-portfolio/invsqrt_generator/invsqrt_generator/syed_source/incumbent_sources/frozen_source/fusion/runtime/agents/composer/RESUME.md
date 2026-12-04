# COMPOSER resume notes (2026-11-12; final update 21:37 PKT, after the STOP order)

Copyright 2026 Syed Asad Ali. Apache-2.0. Credits: Opus and Astra.

All numbers measured on this Mac (exact full-domain proof over 3,133,452 inputs + kme on salts default, 1, 2, 3),
unless labelled modelled.

## Final best (release-ready)

- deliver/q46t10 = run cmp_q46j: Q46, 1,512.0703 expected Toffolis, 1 T, 33 rotations; kme default 80,185.771,
  1 80,185.767, 2 80,185.698, 3 80,185.833; MAX 80,185.833. kmb a3c3caed4e6ac7e2687d4adec7f0bd05b47d7ad431971948ccec3d0c6c2584d2.
  REGEN OK a3c3caed (agents/composer/regen_check.sh rebuilt it from the package alone).
  Official Python verifier (unchanged verify_submission_invsqrt.py, Mac engine), default salt: PASS 80,185.77097186774
  (identical to kme default; log runs/cmp_q46j/final/official_default.log, run after packaging, not inside deliver/q46t10).
  FINAL BEST q46t10 80,185.833 a3c3caed (coordinator order 21:37: all fusion work stopped; Asad submits q46t10).
- Q47 hedge: deliver/q47t4 = cmp_q47d, 1,486.5703, 1 T, MAX 80,730.450, REGEN OK 0057f4da.

## Exact recipe of the final best (cd FG; source tools/env.sh; T=agents/tk_q46/p)

```bash
tools/compose.sh NAME --Q 46 --no-qualify --with $T/patch_endpoint_walk8.py --with $T/q46_loaders.py \
  $T/patch_fwd_narrow.py agents/micro47/q46/patch_w47_body.py agents/composer/p/patch_endpoint_v9e2.py \
  $T/patch_hret_q46.py $T/patch_seedinv.py $T/patch_coefdisp.py agents/prodcoef2/patch_coef2_q46.py \
  agents/prodcoef2/patch_h2ret.py $T/patch_proddisp.py $T/patch_donor_first60.py \
  agents/loader2/p/patch_ld_first20_56b8.py agents/loader2/p/patch_second46_c19_70nb1.py $T/patch_q47_decoder_resynth2.py
echo "post agents/micro47/scripts/relocate_cs2.py" >> runs/NAME/PATCH_ORDER.txt
agents/composer/post_inplace.sh runs/NAME/final NAME $FG agents/micro47/scripts/relocate_cs2.py
tools/qualify.sh runs/NAME/final NAME 3
$PY agents/composer/package_cmp.py NAME --as DELIVERY --note "..." $(cat agents/composer/PACKAGE_EXTRAS_Q46.txt) $(cat agents/composer/PACKAGE_EXTRAS_Q46_more.txt)
agents/composer/regen_check.sh DELIVERY      # must print REGEN OK <sha8>
```
Pieces: micro47 no-pack Q46 body with early a6; width2 endpoint (v9 retired across the endpoint, v10 from one AND), frozen as
agents/composer/p/patch_endpoint_v9e2.py + w2core_e2.py + v9_form_e2.json; prodcoef2 coef2 at 46 (+1) and H2RET (-1.5);
loader2 first loader 56 at work cap 20 and second loader 70 at work cap 19; micro47 CS relocation v2 (-1 Toffoli, -2 T).
Simpler steps: `agents/composer/chain.sh NAME DELIVERY "NOTE" "EXTRAS"` = qualify + package + regen for a proved run.

Regen and official commands:
```bash
agents/composer/regen_check.sh q46t10                       # fresh tree agents/composer/regen/q46t10 must not exist
agents/composer/official_default.sh runs/cmp_q46j/final cmp_q46j 3   # official verifier, default salt only
tools/official.sh runs/cmp_q46j/final cmp_q46j 4                     # all four salts (about 4 x 4-9 min under load)
```

## Delivery history (deliver/, all kme four-salt qualified)

q46t1 1,525.57 (MAX 80,829.803, official 80,829.70712) -> q46t2 1,524.57 (80,783.786, official) -> q46t3 1,522.57 ->
q46t4 1,520.57 -> q46t5 1,519.07 (80,530.777, official) -> q46t6 1,517.07 -> q46t7 1,516.07 (80,392.790, TARGET 2) ->
q46t8 1,514.07 (80,300.795) -> q46t8r same kmb, regen-clean, official 80,300.72127 -> q46t9 1,513.07 1 T (80,231.808) ->
q46t10 1,512.07 1 T (80,185.833). q46t7/q46t8 packages are NOT regen-clean (width2 edited its endpoint files in place
after those builds); exact build copies are in runs/cmp_q46g and runs/cmp_q46h.
Q47 hedges: q47t1 1,490.57, q47t2 1,489.57, q47t3 1,487.57 1 T, q47t4 1,486.57 1 T.

## Pending / open leads (not composed; no proved saving outside q46t10 at the stop)

- s15 history-sign retirement through the Q46 divider inverse: gross 7.5 (placeholder), exact rebuild with k <= 6 ANDs pays;
  SAT k=4 (width2) killed without answer, k=5 (prodcoef2), k=6 (micro47) status on their boards. Patch ready:
  agents/width2/p/patch_hret_q46s.py (env W2_HRET_SAT=15:<form.json>); freeze it with agents/composer/mkpin_hret.py TAG 15:FORM.json
  (plumbing tested: fake 0-AND form gives raw 1,512.57 on the q46t10 list, so final ~1,512.07 - 7.5 + k). Coordinator SAT runs: watch/sat/s15_k{4,5,6}.
- s16 after s15: gross another 6.5 (prodcoef2 placeholder).
- loader2: cap-19 second loader with the 8-helper bank (goal 69); Q47 already has 69 (q47t4).
- Q45: ten blocks need a 46th wire (agents/composer/it45); width2's Q45 map on its board. Break-even at Q45: total < ~1,557 Toffolis.
- The last T (T on q25*q21, 1 Toffoli + 1 T): no free fold into existing rotations (agents/composer/scripts/tfeat.py).
