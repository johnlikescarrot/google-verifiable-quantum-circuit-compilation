#!/usr/bin/env python3
"""Run the legacy NumPy weight refit with a small JAX-only Givens decoder shim.

The historical refit imports ``quantize.decode`` from a module that also imports the
original trainer package.  The one-body refresh needs only that decoder, so inject an
equivalent JAX implementation to avoid importing the unused trainer stack.
"""
from __future__ import annotations

import sys
import types
import inspect
from pathlib import Path

import jax
import jax.numpy as jnp

legacy = Path('/home/user/work/out/legacy/bundle/public_code/lera_dfthc_refit')
sys.path.insert(0, str(legacy))

quantize = types.ModuleType('quantize')


def decode(theta, edges, n):
    u = jnp.zeros((theta.shape[0], n), dtype=theta.dtype).at[:, 0].set(1.0)
    edge_array = jnp.asarray(edges, dtype=jnp.int32)

    def step(u, inputs):
        th, edge = inputs
        p, q = edge[0], edge[1]
        co = jnp.cos(jnp.pi * th)
        si = jnp.sin(jnp.pi * th)
        up, uq = u[:, p], u[:, q]
        u = u.at[:, p].set(co * up - si * uq)
        u = u.at[:, q].set(si * up + co * uq)
        return u, None

    return jax.lax.scan(step, u, (jnp.moveaxis(theta, 1, 0), edge_array))[0]


quantize.decode = decode
sys.modules['quantize'] = quantize

import refit_weights  # noqa: E402

# Preserve any official-accuracy-feasible diagnostic refit even if its lambda_eff
# is a little worse than the input.  This branch is for evidence generation only;
# it does not make the result a cost candidate.
refit_source = inspect.getsource(refit_weights.refit)
old = "if best_m is None or best_m['lambda_eff'] >= start['lambda_eff']:"
new = "if best_m is None:"
if old not in refit_source:
    raise RuntimeError('could not locate the legacy refit fallback condition')
exec(refit_source.replace(old, new), vars(refit_weights))

if __name__ == '__main__':
    refit_weights.main()
