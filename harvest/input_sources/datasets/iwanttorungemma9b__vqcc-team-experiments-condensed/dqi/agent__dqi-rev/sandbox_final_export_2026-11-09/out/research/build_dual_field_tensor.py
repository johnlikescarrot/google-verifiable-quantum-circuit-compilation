"""Build and verify a bilinear tensor for GF(8)[epsilon]/(epsilon^2)."""
import json
from pathlib import Path

MASKS_GF8 = [1, 7, 4, 5, 6, 3]


def gf8_mul(a: int, b: int) -> int:
    """Polynomial-basis product modulo x^3 + x + 1."""
    product = 0
    for i in range(3):
        if (b >> i) & 1:
            product ^= a << i
    for i in range(4, 2, -1):
        if (product >> i) & 1:
            product ^= 0b1011 << (i - 3)
    return product


def solve_masks() -> list[int]:
    equations = []
    for i in range(3):
        for j in range(i, 3):
            row = sum((((m >> i) & 1) & ((m >> j) & 1)) << t
                      for t, m in enumerate(MASKS_GF8))
            equations.append((row, gf8_mul(1 << i, 1 << j)))
    outputs = [0] * len(MASKS_GF8)
    for bit in range(3):
        pivots = {}
        for row, rhs in equations:
            value = (rhs >> bit) & 1
            while row:
                pivot = row.bit_length() - 1
                if pivot in pivots:
                    row ^= pivots[pivot][0]
                    value ^= pivots[pivot][1]
                else:
                    pivots[pivot] = (row, value)
                    break
            assert row or value == 0
        solution = 0
        for pivot, (row, rhs) in sorted(pivots.items()):
            value = rhs
            remaining = row ^ (1 << pivot)
            while remaining:
                low = remaining & -remaining
                value ^= (solution >> (low.bit_length() - 1)) & 1
                remaining ^= low
            solution |= value << pivot
        for t in range(len(outputs)):
            outputs[t] |= ((solution >> t) & 1) << bit
    return outputs


def parity(x: int) -> int:
    return x.bit_count() & 1


def product_in_dual_algebra(x: int, y: int) -> int:
    a0, a1 = x & 7, (x >> 3) & 7
    b0, b1 = y & 7, (y >> 3) & 7
    c0 = gf8_mul(a0, b0)
    c1 = gf8_mul(a0, b1) ^ gf8_mul(a1, b0)
    return c0 | (c1 << 3)


def main() -> None:
    gf8_outputs = solve_masks()
    terms = []
    for m, c in zip(MASKS_GF8, gf8_outputs):
        # c0 = a0*b0; c1 = a0*b1 + a1*b0, using three GF(8) products.
        terms.append({"a": m, "b": m, "c": c | (c << 3), "source": "a0*b0"})
        terms.append({"a": m << 3, "b": m << 3, "c": c << 3, "source": "a1*b1"})
        terms.append({"a": m | (m << 3), "b": m | (m << 3),
                      "c": c << 3, "source": "(a0+a1)*(b0+b1)"})
    checks = 0
    errors = []
    for i in range(6):
        for j in range(6):
            x, y = 1 << i, 1 << j
            got = 0
            for term in terms:
                if parity(term["a"] & x) and parity(term["b"] & y):
                    got ^= term["c"]
            want = product_in_dual_algebra(x, y)
            checks += 1
            if got != want:
                errors.append({"i": i, "j": j, "got": got, "want": want})
    assert not errors, errors
    result = {
        "result": "PASS",
        "algebra": "GF(8)[epsilon]/(epsilon^2)",
        "basis": "1, alpha, alpha^2, epsilon, alpha*epsilon, alpha^2*epsilon",
        "gf8_modulus": "x^3+x+1",
        "gf8_rank": 6,
        "dual_algebra_baseline_rank": len(terms),
        "basis_pair_checks": checks,
        "basis_pair_errors": 0,
        "terms": terms,
        "scope": "Exact bilinear decomposition baseline; bilinearity extends the 36 basis-pair checks to all inputs. This is a local algebra component for possible GF(2^24) Hermite interpolation, not a full 24-bit multiplier or splice.",
    }
    path = Path(__file__).with_name("dual_field_tensor_baseline.json")
    path.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "terms"}, indent=2))


if __name__ == "__main__":
    main()
