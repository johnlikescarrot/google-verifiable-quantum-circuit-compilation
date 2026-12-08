"""`u` must be the full `(N + R*B, N)` row matrix, reconstructed from `angle_words`.

Three Actions runs (20261208T041034Z, 041709Z, 043947Z) died in
`LambdaModel.__init__` with

    ValueError: cannot reshape array of size 0 into shape (9,127,76)

because `u_from_payload` sized the reconstruction by `U.shape[0]` (the stored
panel, `76` rows) instead of by the ANGLE word count (`N + R*B = 1219` rows).
These tests pin the row count to the word table and pin the guard that now
reports the mismatch instead of reshaping zero elements.
"""

from __future__ import annotations

import numpy as np
import pytest

from vqcc.frontier_search import u_from_payload
from vqcc.lambda_frontier import LambdaModel, reconstruct_u
from vqcc.optimizers.dfthcsos_opt import build_balanced_tree_edges, encode_u_to_angle_words


def _payload(n_orb: int = 6, r: int = 2, b: int = 5, brot: int = 7) -> dict:
    edges = build_balanced_tree_edges(n_orb)
    rng = np.random.default_rng(7)
    rows = n_orb + r * b
    u = rng.standard_normal((rows, n_orb))
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    words = encode_u_to_angle_words(u, edges, brot)
    return {
        # the archive stores only the fixed panel here on purpose: the bug was
        # sizing the reconstruction by this shape
        "U": u[:n_orb],
        "W": rng.standard_normal((r, b, 3)) * 0.1,
        "H2_I": rng.standard_normal((r, 3)) * 0.05,
        "angle_words": words,
        "tree_edges": edges,
        "_brot": brot,
    }


def test_u_from_payload_uses_the_word_table_row_count() -> None:
    payload = _payload()
    rows = payload["angle_words"].shape[0]
    assert payload["U"].shape[0] == 6 < rows == 16

    u = u_from_payload(payload)
    assert u.shape == (rows, 6)
    # and it is the quantized table, not the stored panel
    exact = reconstruct_u(rows, payload["angle_words"], payload["tree_edges"], 7)
    assert np.allclose(u, exact)


def test_model_accepts_the_reconstructed_rows() -> None:
    payload = _payload()
    model = LambdaModel(
        u=u_from_payload(payload),
        w_shape=tuple(payload["W"].shape),
        w=payload["W"],
        h2_i=payload["H2_I"],
    )
    assert model.u_rb.shape == (2, 5, 6)
    assert model.vrows.shape == (6, 6)


def test_model_rejects_a_panel_sized_u_with_a_readable_error() -> None:
    payload = _payload()
    with pytest.raises(ValueError, match=r"N \+ R\*B"):
        LambdaModel(
            u=payload["U"],
            w_shape=tuple(payload["W"].shape),
            w=payload["W"],
            h2_i=payload["H2_I"],
        )


def test_u_from_payload_falls_back_to_a_stored_full_table() -> None:
    payload = _payload()
    payload.pop("angle_words")
    rows = payload["U"].shape[0]
    assert u_from_payload(payload).shape == (rows, 6)
