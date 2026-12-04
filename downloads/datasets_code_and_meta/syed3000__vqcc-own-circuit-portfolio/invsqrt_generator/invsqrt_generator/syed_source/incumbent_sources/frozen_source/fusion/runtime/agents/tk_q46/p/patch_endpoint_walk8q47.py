# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0.
# Credits: Opus and Astra.
"""Q47-compatible walk8 endpoint (deferred v10 repayment) (p-free decomposition (2,6,24,0,25), p made at step 8): v[11] and v[10] spares, p retired in walk steps 0-7,
decomposition (0,4,24,0,25), single-helper boundary features; real allocation asserted <= 47.
All 25 R3/R4 edges plus R2 edges (11,13),(10,14),(7,17),(6,18) hold their difference.
Requires patch_endpoint_walk8.py beside it. Replaces only divider.phase_endpoint."""
import importlib.util
from pathlib import Path
_spec = importlib.util.spec_from_file_location('phase_agent_walk8_core_q47', Path(__file__).with_name('patch_endpoint_walk8.py'))
_core = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_core)
_core.QMAX = 47
E_HOLD = set(range(1, 13))
F_HOLD = set(range(13))
R2 = {(11, 13): (0, 2), (10, 14): (0, 3), (7, 17): (3, 6), (6, 18): (4, 7)}


def apply(ctx):
    divider = ctx.phase.BINDING.divider
    assert divider is ctx.old.divider
    divider.phase_endpoint = _core.make_endpoint(ctx.phase, E_HOLD, F_HOLD, R2)
