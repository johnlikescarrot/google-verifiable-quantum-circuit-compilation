# Retained-carry phase repair after terminal-measurement retiming

Built by `out/tools/build_measurement_phase_cache.py`.
SHA-256: `94c989d8561ee298dd7ac9d1e86b79bec695ae42cca1b021098e73925f22c8d5`. Parent source: `inv_syed/syed_hoist.kmx`.

At 7 old HMRs, swap the measured value f into a known-zero cache, HMR
the now-zero original wire to obtain the old random result m, and apply
Z(cache) if m. This has exactly the original Kraus phase (-1)^(mf) while
retaining f coherently. A later CCZ(a,b,c) is replaced by CZ(cache,c) and
Clifford affine corrections using a*b = f XOR L. Erase the cache with HMR
and an exact quadratic representation of f in surviving quantum values.

Every identity and clean cache is certified over all 3,133,452 inputs and
every independent HMR outcome by `out/analysis/syed_cache_selected_certificates.json`. Source-structural
checks preserve scopes, exclude any intervening cache contact, and prevent
overlapping cache lifetimes on one physical wire. The removed CCZs have exact total expected cost
2.0 Toffolis. Added gates and measurements
are Clifford. The 41 arbitrary rotations and features are unchanged.

Official verification: two full-domain salts PASS, costs 96585.73707284 / 96585.62816803, each 3,133,452 inputs. Source all-outcome basis/features and each cache identity pass exact certificates. Whole composed basis/features proof also passes all 3,133,452 inputs and 878 independent outcomes, with no dirty reset.

Credit chain (Apache-2.0 public base): mrmeows/team selenium -> busyaprime (Akmal Xodarev) -> yoyobar -> Syed Asad Ali (syed3000), af846e54422c303c1c2269d8bd14214868e130269c21303218390de81116e440 -> Sol-B terminal HMR retiming -> Sol-B retained-carry phase caches. The staged source and original attribution are in `inv_syed/PROVENANCE.md`.
