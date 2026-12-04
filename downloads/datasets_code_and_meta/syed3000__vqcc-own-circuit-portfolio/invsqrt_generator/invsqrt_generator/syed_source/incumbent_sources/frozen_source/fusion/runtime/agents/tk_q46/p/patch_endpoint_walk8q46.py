# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0.
# Credits: Opus and Astra.
"""Q46-compatible walk8 endpoint: same interface as walk8q47, real allocation asserted <= 46 at
every endpoint allocation (v[10], v[11] spares, p created before walk step 8, decomposition
(2,6,24,0,25), single-helper boundary features, deferred v10 repayment).
One lane fewer than at Q47: 22 of 25 R3/R4 edges hold their difference (e9, e11, f12 keep
CSWAP pairs) and 2 R2 edges ((10,14) steps 0-3, (6,18) steps 4-7).
Requires patch_endpoint_walk8.py beside it. Replaces only divider.phase_endpoint."""
import importlib.util
from pathlib import Path
_spec = importlib.util.spec_from_file_location('phase_agent_walk8_core_q46', Path(__file__).with_name('patch_endpoint_walk8.py'))
_core = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_core)
_core.QMAX = 46
E_HOLD = {1, 2, 3, 4, 5, 6, 7, 8, 10, 12}
F_HOLD = set(range(12))
R2 = {(10, 14): (0, 3), (6, 18): (4, 7)}


def apply(ctx):
    divider = ctx.phase.BINDING.divider
    assert divider is ctx.old.divider
    divider.phase_endpoint = _core.make_endpoint(ctx.phase, E_HOLD, F_HOLD, R2)
