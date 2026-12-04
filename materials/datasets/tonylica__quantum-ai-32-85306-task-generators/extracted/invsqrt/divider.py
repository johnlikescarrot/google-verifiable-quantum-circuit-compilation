"""Port of the v50 apply_best.py half-cell divider rewrite for native v90 KMX."""

from collections import defaultdict
from fractions import Fraction

from lend29 import locate


def extra_rotation(gates):
    """Find the small rotation conjugated by a pair of identical CNOTs."""
    hits = []
    for i, line in enumerate(gates[1:-1], 1):
        if not line.startswith("Z_POW ") or gates[i - 1] != gates[i + 1]:
            continue
        _, wire, exponent = line.split()
        previous = gates[i - 1].split()
        if previous[0] != "CX" or previous[2] != wire:
            continue
        # KMX exponents are half-turns. Keep the published exact 64-bit cutoff.
        angle = Fraction(exponent)
        units = (((angle.numerator << 64) // angle.denominator + 1) >> 1) % (1 << 64)
        if min(units, (1 << 64) - units) < (1 << 40):
            hits.append((i, previous[1], wire))
    if len(hits) != 1:
        raise ValueError(f"Expected one un-routed rotation, found {len(hits)}")
    return hits[0]


def rewrite_divider(gates, exponents):
    rot, control, target = extra_rotation(gates)

    # The shift-zero row ends by removing the X frame on the even remainder.
    for j in range(rot + 1, len(gates) - 2):
        first, middle, last = gates[j:j + 3]
        if first.startswith("X ") and first == last:
            remainder = first.split()[1]
            if middle == f"CX {control} {remainder}":
                break
    else:
        raise ValueError("Missing end of the even-remainder row")
    forward = next(i for i in range(j + 3, len(gates)) if remainder in gates[i].split())
    # These X/CX gates are self-inverse. Their uniquely reversed order identifies
    # the same cut as v50's full-state hash search on the published base.
    context = 17
    undo = list(reversed(gates[forward - context:forward + context]))
    mirror = locate(gates, undo) + context

    before = defaultdict(list)
    after = defaultdict(list)
    changed = gates.copy()
    inject = [f"CX {target} {remainder}", f"CX {control} {remainder}"]
    before[forward] = inject
    before[mirror] = inject[::-1]

    rows = []
    for i in range(forward, mirror - 4):
        row = [line.split() for line in gates[i:i + 5]]
        if not all(len(op) == 3 and op[:2] == row[0][:2] and op[0] == "CX" for op in row):
            continue
        operand, low, low_again, operand_again, carry = [op[2] for op in row]
        if low == low_again == remainder and operand == operand_again and carry != operand:
            rows.append((i, row[0][1], operand, carry))
    if len(rows) != 2:
        raise ValueError(f"Expected the first tail row and its mirror, found {len(rows)}")

    for i, sign, operand, carry in rows:
        before[i + 2].append(f"CCX {operand} {remainder} {carry}")
        erase = next(j for j in range(i + 5, len(gates)) if gates[j].startswith(f"HMR {remainder} "))
        for j in range(i + 5, erase):
            if gates[j].startswith(f"CX {remainder} "):
                changed[j] = f"CX {carry} {gates[j].split()[2]}"
        changed[erase] = f"HMR {carry} {gates[erase].split()[2]}"

    # The leftover wire now holds the original sign XOR the injected literal.
    sign = rows[0][1]
    clear = locate(gates, [f"CX {sign} {remainder}", f"X {target}", f"CX {target} q5"])
    recreate = locate(gates, [f"CX {target} q5", f"X {target}", f"CX {sign} {remainder}"]) + 2
    after[clear] = inject[::-1]
    after[recreate] = inject

    result = []
    for i, line in enumerate(changed):
        if not rot - 1 <= i <= rot + 1:
            result.extend(before.get(i, ()))
            result.append(line)
            result.extend(after.get(i, ()))

    rotations = [i for i, line in enumerate(result) if line.startswith("Z_POW ")]
    for i, exponent in zip(rotations, exponents, strict=True):
        result[i] = f"Z_POW {result[i].split()[1]} {exponent}"
    return result
