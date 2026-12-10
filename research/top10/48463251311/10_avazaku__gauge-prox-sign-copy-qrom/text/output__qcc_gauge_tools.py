import numpy as np

def gauge_cost(a):
    """Sum of squared column L1 norms; the penultimate axis contains rows."""
    a = np.asarray(a, dtype=np.float64)
    return float(np.sum(np.abs(a).sum(axis=-2) ** 2))

def best_pair(x, y):
    """Minimize the true pair L1 objective over a rotation modulo pi/2."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    if x.ndim != 1 or y.shape != x.shape or not np.isfinite([x, y]).all():
        raise ValueError('Use two finite one-dimensional columns of equal length.')
    half_pi = np.pi / 2
    roots = np.mod(np.concatenate([np.arctan2(-x, y), np.arctan2(y, x)]), np.pi)
    edges = np.unique(np.r_[0., roots[(roots > 1e-13) & (roots < half_pi-1e-13)], half_pi])
    mid = (edges[:-1] + edges[1:]) / 2
    c, s = np.cos(mid)[:, None], np.sin(mid)[:, None]
    sx, sy = np.sign(c*x + s*y), np.sign(-s*x + c*y)
    ax, ay, bx, by = sx@x, sx@y, sy@x, sy@y
    aa, bb, cc = ax*ax + by*by, ay*ay + bx*bx, ax*ay - bx*by
    stationary = np.mod(.5*(np.arctan2(2*cc, aa-bb) + np.pi), np.pi)
    inside = stationary[(stationary > edges[:-1]+1e-13) & (stationary < edges[1:]-1e-13)]
    theta = np.r_[edges, inside]
    c, s = np.cos(theta)[:, None], np.sin(theta)[:, None]
    nx, ny = c*x + s*y, -s*x + c*y
    cost = np.abs(nx).sum(axis=1)**2 + np.abs(ny).sum(axis=1)**2
    j = int(np.argmin(cost))
    before = np.abs(x).sum()**2 + np.abs(y).sum()**2
    if cost[j] >= before-max(1e-14, before*2e-15):
        return x.copy(), y.copy(), 0.
    return nx[j], ny[j], float(before-cost[j])

def require_sign_copy_bytes(values):
    """Reject invalid targets before using a sign-copy encoded-domain loader."""
    values = np.asarray(values)
    if not np.issubdtype(values.dtype, np.integer):
        raise TypeError('Expected integer bytes; floats must not be silently truncated.')
    if np.any(values < 0) or np.any(values > 255):
        raise ValueError('Expected 8-bit values from 0 to 255.')
    if np.any(((values >> 7) ^ (values >> 6)) & 1):
        raise ValueError('Unsupported target: bit7 must equal bit6 in every word.')
    return values.astype(np.uint8, copy=False)

def replace_coefficients(source_npz, weights, identity_offsets, destination):
    """Copy an NPZ, changing only W/H2_I. This is a format guard, not physical verification."""
    from pathlib import Path
    source_npz, destination = Path(source_npz), Path(destination)
    if source_npz.resolve() == destination.resolve():
        raise ValueError('Use a new destination to retain the baseline.')
    with np.load(source_npz, allow_pickle=False) as archive:
        original = {key: np.array(archive[key], copy=True) for key in archive.files}
    candidate = dict(original)
    for key, value in [('W', weights), ('H2_I', identity_offsets)]:
        value = np.asarray(value)
        if value.shape != original[key].shape or value.dtype != original[key].dtype:
            raise ValueError(f'{key}: keep baseline shape and dtype')
        if not np.issubdtype(value.dtype, np.floating) or not np.isfinite(value).all():
            raise ValueError(f'{key}: expected finite floating-point coefficients')
        candidate[key] = np.array(value, copy=True)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('wb') as stream:
        np.savez(stream, **candidate)
    with np.load(destination, allow_pickle=False) as saved:
        assert set(saved.files) == set(original)
        for key in original:
            expected = candidate[key] if key in ('W','H2_I') else original[key]
            assert np.array_equal(saved[key], expected), key
    return destination

def polish_gauge(a, sweeps=3):
    a = np.array(a, dtype=float, copy=True)
    if a.ndim != 2 or not np.isfinite(a).all():
        raise ValueError('Use a finite matrix with rows and columns.')
    history = [gauge_cost(a)]
    for _ in range(sweeps):
        for i in range(a.shape[1]):
            for j in range(i + 1, a.shape[1]):
                a[:, i], a[:, j], _ = best_pair(a[:, i], a[:, j])
        history.append(gauge_cost(a))
    return a, np.array(history)
