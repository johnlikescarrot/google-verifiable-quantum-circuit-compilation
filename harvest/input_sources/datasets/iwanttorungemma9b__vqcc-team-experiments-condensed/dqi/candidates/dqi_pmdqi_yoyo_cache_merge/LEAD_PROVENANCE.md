# DQI: pm-dqi yoyo_cache_on_symmetric_merge (sha256 34695cf9ce0e3a4269b8bab2f9acd13890c76f78c331bf03737b6ffecda177d4)
Built by pm-dqi (Novita acct3). It transfers yoyobar's public one-CCZ cache rewrite (7 exact KMX hunks, from parent cf73061e to
public output 2e4edf89) onto the team-best symmetric merge 36da4d7c (Syed Asad Ali 2c94a1d5 + our 34 disjoint exact hunks).
The hunks are disjoint from the merge's changed spans and have matching 12-line contexts. Q892, static T 395,568 (-1).
Credits: yoyobar (cache rewrite), Syed Asad Ali, Atakan Aldemir, MAIDANG/daifanhao, SomeJoint/Agniv Banerjee, Ali Haydar Ozdag,
James Day/jday96314 (see the DQI lineage credits in candidates/inv_pub_v11_hosen_95621d7e/OZER_V23_CREDITS.md and
YOYO_V36_CREDITS.md).
Lead official verification (unmodified verifier, Modal size l, 102,400 shots each), run 19:18 UTC on 2026-11-07:
- lead-yy-b: PASS 374,669,311,952 (0 value / 0 phase errors), mean T 395,286.23
- lead-yy-a: PASS 376,390,197,584 (0 value / 1 phase error)
- PAIRED on pm-dqi's salt-B seed (the candidate showed 1 value + 1 phase error there): the BASELINE 36da4d7c fails identically
  (1/1), so the error is the lineage's inherent rare failure (~5e-6/shot), not the transferred hunk. Mean T on identical shots:
  candidate 395,286.379 vs baseline 395,287.368 (-0.989).
pm-dqi's evidence: empty salt PASS 374,669,377,524 (0/0); paired seed 20261107 PASS 0/0 for both (-0.94 mean T).
Stored xz-compressed; decompress with xz -dc dqi.kmb.xz and check SHA256.
