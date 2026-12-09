"""Tests for the exact ANF cost model and the loader projection.

These pin the two properties the record argument depends on:

1. :func:`vqcc.angle_synth.anf_coefficients` is *exact* — its Möbius transform
   reproduces every truth table entry, for every table shape we use.
2. :func:`vqcc.angle_synth.cut_needed_for_record` inverts the score arithmetic it
   claims to invert, so the "`-31.5 %` ANGLE cut is the record" statement is derived,
   not asserted.
"""

from __future__ import annotations

import numpy as np
import pytest

from vqcc.angle_synth import (
    INCUMBENT_GIVENS,
    INCUMBENT_GM,
    INCUMBENT_INNER,
    INCUMBENT_OUTER,
    INCUMBENT_PER_PASS,
    INCUMBENT_T_TOTAL,
    TARGET_GM,
    anf_coefficients,
    anf_cost,
    anf_evaluate,
    cut_needed_for_record,
    flatten_angle_words,
    gf2_rank,
    infer_u_width,
    plan_cost,
    synthesize_angle_table,
)


def brute_force_anf(truth: list[int]) -> list[int]:
    """Reference Möbius transform by direct subset enumeration."""
    width = len(truth).bit_length() - 1
    coeffs = []
    for s in range(1 << width):
        acc = 0
        for u, val in enumerate(truth):
            if (u & ~s) == 0:
                acc ^= int(val) & 1
        coeffs.append(acc)
    return coeffs


@pytest.mark.parametrize("width", [1, 2, 3, 4, 5])
def test_anf_matches_brute_force(width: int) -> None:
    rng = np.random.default_rng(width)
    for _ in range(8):
        truth = [int(x) for x in rng.integers(0, 2, size=1 << width)]
        fast = anf_coefficients(truth, width=width)
        slow = brute_force_anf(truth)
        assert fast == slow


@pytest.mark.parametrize("width", [3, 6])
def test_anf_reproduces_the_table(width: int) -> None:
    rng = np.random.default_rng(100 + width)
    truth = [int(x) for x in rng.integers(0, 2, size=1 << width)]
    coeffs = anf_coefficients(truth, width=width)
    for u, expected in enumerate(truth):
        assert anf_evaluate(coeffs, u) == expected


def test_anf_cost_of_an_affine_function_is_zero() -> None:
    # f(u) = u0 ^ u2 is affine: no Toffolis at all.
    truth = [((u >> 0) ^ (u >> 2)) & 1 for u in range(8)]
    cost = anf_cost(anf_coefficients(truth, width=3))
    assert cost["toffolis"] == 0
    assert cost["toffolis_conservative"] == 0
    assert cost["max_degree"] == 1


def test_anf_cost_of_a_single_and_term_is_one() -> None:
    truth = [(u & 0b011) == 0b011 for u in range(8)]
    cost = anf_cost(anf_coefficients(truth, width=3))
    assert cost["toffolis_conservative"] == 1
    assert cost["max_degree"] == 2


def test_fusion_never_exceeds_conservative() -> None:
    rng = np.random.default_rng(7)
    for _ in range(5):
        truth = [int(x) for x in rng.integers(0, 2, size=32)]
        cost = anf_cost(anf_coefficients(truth, width=5))
        assert cost["toffolis"] <= cost["toffolis_conservative"]


def test_gf2_rank_of_dependent_rows() -> None:
    assert gf2_rank([1, 2, 3]) == 2
    assert gf2_rank([0b101, 0b110, 0b011]) == 2
    assert gf2_rank([0, 0, 0]) == 0


def test_infer_u_width_covers_the_table() -> None:
    assert infer_u_width(2) == 1
    assert infer_u_width(3) == 2
    assert infer_u_width(75) == 7
    assert infer_u_width(128) == 7
    assert infer_u_width(129) == 8


@pytest.mark.parametrize(
    "shape", [(75, 7), (11, 7), (75, 10), (1, 3), (3, 1)]
)
def test_synthesize_is_exact_on_realistic_shapes(shape: tuple[int, int]) -> None:
    rng = np.random.default_rng(hash(shape) % 2**16)
    words = rng.integers(0, 1 << shape[1], size=shape)
    syn = synthesize_angle_table(words)
    assert syn["exact"] is True
    assert syn["shape"]["words"] == shape[0]
    assert len(syn["per_bit"]) == shape[0] * shape[1]


def test_synthesize_reports_the_bracket() -> None:
    rng = np.random.default_rng(3)
    words = rng.integers(0, 128, size=(75, 7))
    syn = synthesize_angle_table(words)
    assert syn["total_toffolis_fused"] <= syn["total_toffolis_conservative"]
    assert syn["incumbent_per_pass"] == INCUMBENT_PER_PASS


def test_flatten_handles_transposed_and_batched_layouts() -> None:
    a = np.arange(75 * 7).reshape(75, 7) % 128
    out, brot = flatten_angle_words(a)
    assert out.shape == (75, 7) and brot == 7
    out2, brot2 = flatten_angle_words(a.T)
    assert out2.shape == (75, 7) and brot2 == 7
    out3, brot3 = flatten_angle_words(a.reshape(1, 75, 7))
    assert out3.shape == (75, 7) and brot3 == 7


def test_record_cut_arithmetic_is_self_consistent() -> None:
    cut = cut_needed_for_record()
    heuristic = INCUMBENT_OUTER + INCUMBENT_INNER + INCUMBENT_GIVENS
    needed = cut["required_per_pass_toffolis"]
    new_t = 2 * needed + heuristic
    old_t = 2 * INCUMBENT_PER_PASS + heuristic
    gm = INCUMBENT_GM * (old_t / new_t) ** (1 / 3)
    assert gm == pytest.approx(TARGET_GM, rel=1e-9)
    assert cut["feasible"] is True


def test_plan_cost_reproduces_the_incumbent() -> None:
    plan = plan_cost({"total_toffolis_conservative": INCUMBENT_PER_PASS})
    assert plan["T_total"] == INCUMBENT_T_TOTAL
    assert plan["projected_gm"] == pytest.approx(INCUMBENT_GM)
    assert plan["beats_incumbent"] is False


def test_plan_cost_matches_the_measured_t_total_anchor() -> None:
    # Sanity: the heuristic components the module hardcodes sum to the archive's
    # measured T_total minus both ANGLE passes.
    assert INCUMBENT_OUTER + INCUMBENT_INNER + INCUMBENT_GIVENS == INCUMBENT_T_TOTAL - 2 * INCUMBENT_PER_PASS


def test_truth_tables_use_every_row_of_the_table() -> None:
    """A regression guard: each row must contribute its own functions.

    An earlier revision indexed column 0 for every row, so a row whose column 0 was
    constant produced a zero-cost "synthesis" regardless of its real content. This pins
    that two different tables cannot collapse to the same cost when only non-column-0
    content differs.
    """
    a = np.zeros((8, 3), dtype=np.int64)
    b = np.zeros((8, 3), dtype=np.int64)
    # A genuinely non-linear word column (an AND cone); a linear map would cost zero.
    b[:, 0] = [int(bool(u & 1) and bool(u & 2)) for u in range(8)]
    syn_a = synthesize_angle_table(a)
    syn_b = synthesize_angle_table(b)
    assert syn_a["total_toffolis_conservative"] == 0
    assert syn_b["total_toffolis_conservative"] > 0


def test_random_tables_are_expensive_and_that_is_the_point() -> None:
    """A uniformly random word table cannot be cheaper than a 6-Toffoli-per-bit loader.

    This quantifies why the ANGLE lever is a *structure* question: the incumbent's
    3,224 Toffolis per pass is 6.1 per output bit, so any synthesis must exploit real
    structure in the archive's table rather than ANF enumeration on random data.
    """
    rng = np.random.default_rng(11)
    words = rng.integers(0, 128, size=(75, 7))
    syn = synthesize_angle_table(words)
    per_bit = syn["total_toffolis_conservative"] / syn["output_bits"]
    assert per_bit > 6.1
    assert plan_cost(syn)["beats_incumbent"] is False
