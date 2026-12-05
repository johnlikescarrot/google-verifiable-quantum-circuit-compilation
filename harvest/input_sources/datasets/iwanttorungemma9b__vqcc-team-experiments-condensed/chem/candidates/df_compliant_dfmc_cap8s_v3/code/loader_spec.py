"""Shared, authoritative spec for the dfthcsos ANGLE_k loader problem (read-only reference).

Address a in [0, L), L = 1220 (11-bit selection).  Split: z = a & 15 (low 4 bits), y = a >> 4 (0..76).
Grid = 77*16 = 1232 cells; cells a >= 1220 are padding (don't-care, never simulated by the verifier).

Circuit k must XOR delta_k(a) = batch_k(a) ^ batch_{k-1}(a) (40 bits = 5 words x 8 bits, little endian,
bit index = 8*word + bit) into the word registers, leave workspace clean, phase unflipped.

"Product" format (one Toffoli each, controls of the form y-function XOR z-function):
    Ay, By : uint8 (t, 77)   y-functions (value per y block)
    az, bz : uint8 (t, 16)   z-functions as truth tables over z = 0..15
    c      : uint8 (t, 40)   fan-out of the product into word bits
    f_i(a) = (Ay[i,y] ^ az[i,z]) & (By[i,y] ^ bz[i,z])
A decomposition is VALID for circuit k iff for every word bit j there exist a y-function F_j and a
z-function G_j with  delta_k[a, j] == XOR_i c[i,j] f_i(a)  ^  F_j(y)  ^  G_j(z)   for all a < 1220.
(F, G are "free": the 69-AND y-basis + 11-AND z-monomial infrastructure makes them CX-only.)
Infrastructure cost per circuit = 80 Toffolis (69 y-basis + 11 z-monomials), product cost = t.
"""
from __future__ import annotations
import numpy as np

SUB = '/workspaces/dfthc_work/candidates/df_compliant_clean_target_shared/submission.npz'
L, Y, J, BROT, K = 1220, 77, 5, 8, 15


def load_words(path: str = SUB) -> np.ndarray:
    return np.load(path)['angle_words'].astype(np.int64)        # (1220, 75)


def delta_bits(words: np.ndarray, k: int) -> np.ndarray:
    """(1220, 40) uint8 delta table of circuit k, column 8*w + b."""
    b = np.zeros((words.shape[0], J), np.int64)
    cols = words[:, k * J:(k + 1) * J]; b[:, :cols.shape[1]] = cols
    p = np.zeros_like(b)
    if k > 0:
        pc = words[:, (k - 1) * J:k * J]; p[:, :pc.shape[1]] = pc
    d = b ^ p
    return ((d[:, :, None] >> np.arange(BROT)) & 1).reshape(words.shape[0], J * BROT).astype(np.uint8)


def product_values(Ay, az, By, bz) -> np.ndarray:
    """(t, 1232) uint8 values of every product on the full grid."""
    a = np.arange(Y * 16); y = a >> 4; z = a & 15
    return ((Ay[:, y] ^ az[:, z]) & (By[:, y] ^ bz[:, z])).astype(np.uint8)


def _free_basis() -> np.ndarray:
    a = np.arange(Y * 16); y = a >> 4; z = a & 15
    cols = [(y == v).astype(np.uint8) for v in range(Y)] + [(z == v).astype(np.uint8) for v in range(1, 16)]
    return np.array(cols).T[:L]                                    # (1220, 92)


def _solve(A: np.ndarray, B: np.ndarray):
    """Solve A X = B over GF(2) (A n x k, B n x m); return X or None."""
    A = (A & 1).astype(np.uint8); B = (B & 1).astype(np.uint8)
    n, k = A.shape
    M = np.concatenate([A, B], 1).copy(); r = 0; piv = []
    for col in range(k):
        if r == n: break
        nz = np.nonzero(M[r:, col])[0]
        if len(nz) == 0: continue
        p = r + nz[0]
        if p != r: M[[r, p]] = M[[p, r]]
        rows = np.nonzero(M[:, col])[0]; rows = rows[rows != r]
        if len(rows): M[rows] ^= M[r]
        piv.append(col); r += 1
    if np.any(M[r:, k:]): return None
    X = np.zeros((k, B.shape[1]), np.uint8)
    for i, col in enumerate(piv): X[col] = M[i, k:]
    return X


def check_products(delta: np.ndarray, Ay, az, By, bz, c) -> bool:
    """Exact address-domain validity check (see module docstring)."""
    P = product_values(Ay, az, By, bz)[:, :L]                      # (t, 1220)
    resid = delta ^ ((P.T.astype(np.int64) @ c.astype(np.int64)) & 1).astype(np.uint8)
    return _solve(_free_basis(), resid) is not None


def tensor_mod_free(delta: np.ndarray, pad: np.ndarray | None = None) -> np.ndarray:
    """Hard part of the target: (76, 15, m) GF(2) tensor [y mod const, nonconstant z-monomial, bit].
    Padding cells (a >= 1220) are filled with `pad` (default 0); note they are really don't-cares."""
    m = delta.shape[1]
    full = np.zeros((Y * 16, m), np.uint8); full[:L] = delta
    if pad is not None: full[L:] = pad
    T = full.reshape(Y, 16, m).copy()
    for i in range(4):                       # Moebius transform over z -> ANF coefficients
        for zz in range(16):
            if zz >> i & 1: T[:, zz] ^= T[:, zz ^ (1 << i)]
    T = T[:, 1:, :]
    T = T ^ T[0:1]
    return T[1:]
