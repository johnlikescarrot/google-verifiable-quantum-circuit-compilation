# Measurement-retiming rewrite (negative result)

Applied the hoisted rewrite to all 15 dfthcsos loader circuits (`angle_k_0..14`).
HMRs were moved in every circuit (73-78 per circuit), but zero `CCX` instructions
were converted to `CZ` in any circuit. All Toffoli counts are unchanged
(270-297 per circuit); total unaffected. The exactness rewrite moved
measurement tails, yet no target was a `CCX` write operand, so no Toffoli savings.

Per-circuit counts are in `results.json`. No candidate built or verified because
the conversion gate was not met.
