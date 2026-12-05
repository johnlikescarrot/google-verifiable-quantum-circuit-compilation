import numpy as np
import kickmix as km
from dfthcsos.scoreinfra.circuits import register_layout, _check_state
SHOTS = 64

def xor_check(c, delta, seed, promise_equal=False):
    """Run c on every address, SHOTS times, each shot with its own random words z in the five word registers: the
    words must become z XOR delta[a], with the selection unchanged, the workspace clean and no phase flipped. A second
    run must give back z."""
    n = len(delta)
    layout = register_layout([c])
    address = np.tile(np.arange(n, dtype=np.int64), SHOTS)
    abits = ((address[None, :] >> np.arange(len(layout.selection))[:, None]) & 1).astype(bool)
    z = np.random.default_rng(seed).integers(0, 256, size=(n * SHOTS, 5), dtype=np.int64)
    if promise_equal:
        z = (z & 127) | ((z & 64) << 1)
    sim = km.Simulator(batch_size=n * SHOTS, debug_print=False, seed=seed)
    sim.use_same_registers_as(c)
    sim.write_across_shots(layout.selection, abits)
    for j, w in enumerate(layout.words):
        sim.write_across_shots(w, ((z[:, j][None, :] >> np.arange(8)[:, None]) & 1).astype(bool))
    for label, want in (('forward', z ^ np.tile(delta, (SHOTS, 1))), ('back', z)):
        sim.do(c)
        _check_state(sim, c, layout, abits, label)
        got = np.stack([(np.int64(1) << np.arange(8)) @ sim.read_across_shots(w).astype(np.int64)
                        for w in layout.words], axis=1)
        assert np.array_equal(got, want), f'{label}: the words are not z XOR delta'
