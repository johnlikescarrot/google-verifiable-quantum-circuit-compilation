## Mission dqi-norm (task dqi): exact resynthesis of the unextract reverse-normalization blocks of the public-best DQI circuit
Public best: Q 892, static Toffolis 395,675 (mean 395,393), cost 374,767,710,993.6 (sha b4bbf86d…; source NOT public: syed3000 v7 decoder
+ Atakan chain-cache rewrites). The full 529 MB circuit does not fit this sandbox; a finished local agent extracted what you need into
/home/user/work/bundle/dqi_block_testbed/ (read log_summary.json first): unextract.kmx.xz (the 5.8 M-line unextract section as text;
`xz -dk` it, stream it, never load all lines into Python objects at once), *.blocks.txt / *.heads.txt / *.timeline.txt / unextract.coarse.txt
(word-level breakdowns), blockio_g15.json + probe_g15*.npz (qubit values at chosen lines over 256 shots), bittrace_*.json (classical-bit
interface), scripts/ (probe.py, blockio.py, bittrace.py, blocks.py, heads.py, timeline.py, gfmodel.py, g15model.py, explain.py).
Facts: unextract 96,903 Toffolis vs extract 59,169. Of the excess ≈ 24.9 k are scalar returns ((2g−2)×99 per external group + 32×42),
judged structurally required; ≈ 12.8–14.8 k are REVERSE NORMALIZATION blocks: ≈ 1,522 (g ≤ 9) / 1,604 (g ≥ 11) Toffolis per group in
reverse vs 484 / 531 forward. Group 15's block = unextract-relative lines 1,106,770–1,157,106, 1,368 Toffolis, interface: in = W: R = x (24
qubits), u = 1/D_f (24); S60/61 = (N0+B0)/D_f; S62/63 = (L0P+h0)/D_f²; 24 classical gauge bits from the forward HMR of D_f. Out = W: D_f
(24); S60/61: N_f; S62/63: L0P; 24 classical bits (HMR of N0+B0) consumed after the scalar return. Only 2–4 work qubits are free during
the block (48 hold x and 1/D_f), so it uses in-place chart-based GF(2^24) arithmetic (~60 chart-flag CSWAPs + 24 pole CSWAPs per group).
Goal: a cheaper EXACT block with the same interface and no extra peak qubits (Q stays 892; 1 extra qubit costs ≈ 886 Toffolis) — e.g.
better in-place multiply/inverse schedules in the tower field, merging the multiplication by D_f with the inversion, using the 24 classical
gauge bits / measurement-based uncomputation, removing redundant recomputation. ≈ 2,800 Toffolis saved in total (≈ 230 per group over
12 groups) reaches the team goal. Build your replacement for group 15 first; prove it equal to the original block (algebraically + by
simulating both blocks standalone in kickmix on ≥ 10^5 random interface-consistent inputs and several HMR seeds), then generalize to all
groups. Deliver the replacement blocks as kmx text with exact line ranges to splice, plus your evidence; the lead splices them into the
full circuit and runs the official verifier at full size. Write `LEAD REQUEST: …` at the top of REPORT.md for anything that needs the full
circuit (the lead has a 15 GB machine).
