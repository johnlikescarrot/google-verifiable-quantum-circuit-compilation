# cap8s_v3 (df-mc): target-free products + exact sequence-aware z-cache planning (best df-mc candidate)

submission.npz is byte-identical to /workspaces/dfthc_work/candidates/df_compliant_clean_target_shared/submission.npz.
The products are unchanged public decompositions from agents2/pkg/df_compiler/dfcx_decomp: public_decomp{0..10}.npz and
public_lower{11..14}.npz. Products: 217/216/216/216 for k=0-3 and 195 for k=4-14. The y-basis is 69 ANDs per loader.
Only the z-monomial cache ANDs changed.

Method (code/):
1. emit_cap8.py is df-xor-a's emit_clean_target_shared.py with one change. A multi-output product is an in-place Toffoli on
   its first destination payload bit p_j, fanned out by CX conjugation: `CX(p_j->p_k) for k in fan[1:]; CCX(q1,q2,p_j);
   CX(p_j->p_k) for k in fan[1:]`. For any payload, p_k -> p_k ^ q1q2 and p_j -> p_j ^ q1q2. It is a unitary, with no
   measurement and no phase fix. The incumbent already did this for single-output products. No clean target qubit is
   needed, so all 8 workspace z slots hold z-monomial caches.
2. emit_cap8s.py plans phases with seq_zplan.solve_seq, an exact MILP over ordered phases. Each phase holds ≤ 8 nonlinear z
   monomials and is closed under (overlapping) factorization. Every product's z-need set lies in some phase. Cost = number
   of cache ANDs; masks live in consecutive phases are kept. MBU erasure uses any factorization live at erase time: the
   CZ(a,b) fix equals (−1)^m because a·b = m as functions. The self-check simulates all 1,232 grid cells. Every HMR must be
   immediately followed by its conditional CZ, whose controls multiply exactly to the erased value; this covers both
   measurement branches. All 40 outputs and a clean workspace are also checked.
   Phase plans are saved in plans/plan_k*.json. REBUILD.sh regenerates every loader byte-for-byte (PLAN_IN for the
   cap8s loaders; emit_cap8.py for k = 1,4,6,8,10,11).

Toffolis per forward pass (CCX):
| k | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| incumbent | 302 | 301 | 301 | 301 | 280 | 280 | 280 | 282 | 282 | 280 | 280 | 280 | 280 | 280 | 280 | 4289 |
| cap8s_v3 | 298 | 299 | 299 | 298 | 278 | 278 | 278 | 278 | 278 | 278 | 278 | 278 | 277 | 277 | 278 | 4250 |
| z-cache ANDs | 12 | 14 | 14 | 13 | 14 | 14 | 14 | 14 | 14 | 14 | 14 | 14 | 13 | 13 | 14 | 205 |
| emitter | s | 8 | s | s | 8 | s | 8 | s | 8 | s | 8 | 8 | s | s | s | |
(8 = emit_cap8.py; s = emit_cap8s.py with the saved plan. The incumbent used 244 z-cache ANDs.)
Every z-cache count is optimal for monomial caches with 8 slots. For k = 1,2,4-11,14 every pair of the 11 nonlinear z
monomials co-occurs in some product, so ≥ 14 by Helly's theorem (see the df-mc REPORT). For k = 3,12,13 the floor is 13 by
the same argument. For k = 0 the MILP proves 12 optimal for P ≤ 5 phases.

Evidence:
- XOR contract checker /workspaces/dfthc_work/xor_contract/xor_contract.py, 8 trials (zero payload, verifier payload,
  6 random payloads) at seeds 12345 and 98765: all_ok=true, 0 bad shots on all 15 loaders, toffoli 8500.
- Official verifier (unmodified): salts dfmc-a and dfmc-b PASS with identical results. Score 303,596,804.8558826, T 15,162,
  Q 427, angles 4,250/pass at 128 qubits, lambda_eff 46.8935195217, 78,080 shots.
- Against the incumbent 305,158,640.4171: −1,561,835.56 (−0.512 %).

SHA-256:
```
    08328f78f9398d0385fe9745b803a5918996d9619cb19f6eab900d6314699b81  angle_k_0.kmb
    23e61960e5f42eda3507f3758e1447fa8b78d9164c7fa5ccdabe51cb80bafb98  angle_k_1.kmb
    e6db10d3999cc23f9652a78584502399b18a8a24c452540fba9edbaf96ec7843  angle_k_10.kmb
    b7a30097d7382200057380121b91b46c2979e13c5d3700a9d8645bfe9ea0fb6b  angle_k_11.kmb
    ce9d8223794edc5a60774ed4fd7fa636e975fb381597badeb658e2669ef6c6a8  angle_k_12.kmb
    698f2b6784273e659e09b1786557fff7969c4b4b26185d3db13ac96737daafc0  angle_k_13.kmb
    dd7df7f87d18828eb543cdd171a8826fa0f81d27b71b74c97fa3f3d2d61d7584  angle_k_14.kmb
    5499eeb8b423d6d76727f1e5ec157b942d3b82ba3ca56280df2fec0b6d29447c  angle_k_2.kmb
    accaa85cf2f7805d86b1c373a00c1fe8c6fe8aba8fb9f8acf24a2279373cf78f  angle_k_3.kmb
    ac90abe12b65cd772f7a8b80c352985ac12658014e7cc50d0c127f4e9094047b  angle_k_4.kmb
    9ea88b4698e4d5ec6508034fb0d9a7061f524c138588e37be516476c4813018d  angle_k_5.kmb
    9415bf4dd164e362698bbbd6d888802658c4c46c45df6f1ad01d28de1586ee3e  angle_k_6.kmb
    a520fdc896a609f4c23bc726fda033fa64180f612fe8dda0594c09c5e39bf4ce  angle_k_7.kmb
    e1b42431d25e015c3ae74f299eba292eda8263b87a953097f7f88282612dbf8b  angle_k_8.kmb
    cacbee05fb2fb33bd2d928f5e7bb39e3e85ef4cffcaa054109a10f304fceebd2  angle_k_9.kmb
    1025cce6767c82dc5804b77e95e5066abfbf783832aa5879ca47b40e7bdfd244  submission.npz
    628d586b365445541cfbfd048d922d77c5415f70f445f08fb217d1db614faeeb  code/build_one.py
    f71e598ab89069a25e1160cee7d9bb734538ec8e21dca2123dfc73542e76fac7  code/emit_cap8.py
    6f4817cfa75a4109056f55af88b126f3a0c1246ec986a0055104e70098edffec  code/emit_cap8s.py
    430e21a45c839373395648812d7094483e740d6df8335a9b44a632c9e9c655d6  code/emit_clean_target_shared.py
    529fa08e3a3fa33a6d4d97d878b0ad09582ae0b4af3a8a36732a70f6a101d779  code/extract_plan.py
    f7eadec1b8eaf55d904d61789c7ceec15e8426230876258e81d6e6e04b4d0784  code/loader_spec.py
    61ccd6262fa0bcf1c9ca4e5bf8f89567294c028119881ca5b7415a9e9cf0e7e7  code/phase_cover_clean.py
    df282728a271e47f2fafa6d9313528f5e1837936236aa6124baae500b1ab3327  code/seq_zplan.py
    c5a79b67e3ac74b9d881b1313a8c67cafa24fac4962c1017fe69b61d4bca0ecf  plans/plan_k0.json
    ed4b1d1e3526e6cbba72f2666c81e70e401f7d880abc6e994d517f6536ed8b4b  plans/plan_k12.json
    b9443a7da92499c52251e067d420934b557cef4479acf8cd9741c62cad8f4a35  plans/plan_k13.json
    f40639136c1c7224d765729e9f5322d1164d3f298940ebde466da4d998af5eee  plans/plan_k14.json
    6222f4c665d3304e6a47b076c3106a3396c81fb5b4d07a5323f4bd4a1d1b93ec  plans/plan_k2.json
    439f8565c2738b94dc277eb75b18e2e78372e116e0bca06a19b6aeb0d865d666  plans/plan_k3.json
    0663702543aaff1c4ffe593f81838acb26509c0d6c1cfdc1bb10aed6b9730a5c  plans/plan_k5.json
    0663702543aaff1c4ffe593f81838acb26509c0d6c1cfdc1bb10aed6b9730a5c  plans/plan_k7.json
    0663702543aaff1c4ffe593f81838acb26509c0d6c1cfdc1bb10aed6b9730a5c  plans/plan_k9.json
    bde431592f2a9d6e1cfce4dc524af9ed64d6bad3e519eca3f17e6ed0a2e5cd88  official_dfmc-a.json
    bde431592f2a9d6e1cfce4dc524af9ed64d6bad3e519eca3f17e6ed0a2e5cd88  official_dfmc-b.json
    218f9307363c88c7e601e5cf0510aa70fc5fd4a9e749aeebcf37ca3ce048c2dd  xor_contract_seed12345.json
    373bcf42ff808bdf18f580014168ef08c1be8aa7538f23d4b989bfe8b27b290b  xor_contract_seed98765.json
    d9bf9a772b1ec7258ff029840e405d88c231098ce76b115e3344f84bfee3106b  REBUILD.sh
```
