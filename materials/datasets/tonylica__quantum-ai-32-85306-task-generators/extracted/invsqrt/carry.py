"""Emit the q29 carry schedule and bind it using the published v220 transplant."""

from lend29 import locate, transplant


def carry_window():
    # q29 holds an affine function of four live wires. XOR it out to get
    # temporary carry storage. Restore that same function after the last HMR.
    loan = [f"CX q{source} q29" for source in (5, 7, 9, 10)] + ["X q29"]
    block = [*loan, "NEG if b13", "CX q6 q28", "CX q13 q28"]
    # Each row computes the next carry into a clean wire. The previous
    # measurement outcome supplies its sign correction from the second row on.
    rows = list(zip((6, 7, 8, 9, 10, 11, 12),
                    (28, 27, 26, 25, 0, 1, 2),
                    (13, 29, 30, 31, 32, 33, 36),
                    (29, 30, 31, 32, 33, 36, 37), strict=True))
    for i, (a, b, cin, cout) in enumerate(rows):
        if i:
            block.extend([f"CX q{a} q{b}", f"CX q{cin} q{b}", f"Z q{cin} if b{52 + i}"])
        frame = [f"CX q{a} q{b}", f"CX q{cin} q{a}"]
        block.extend([*frame, f"CCX q{a} q{b} q{cout}", *frame[::-1], f"CX q{cin} q{cout}"])

    # Apply the highest carry to q4 and pay its measurement phase on q37,q3.
    block.extend(["CX q37 q3", "Z q37 if b59", "CCX q37 q3 q38", "CX q37 q38",
                  "CX q38 q4", "Z q38 if b27", "CZ q38 q4 if b13", "Z q38 if b13",
                  "CX q37 q38", "HMR q38 b1402", "CZ q37 q3 if b1402"])
    for bit, (a, b, cin, cout) in enumerate(reversed(rows), 1403):
        frame = [f"CX q{a} q{b}", f"CX q{cin} q{a}"]
        block.extend([f"CX q{cin} q{cout}", f"HMR q{cout} b{bit}",
                      *frame, f"CZ q{a} q{b} if b{bit}", *frame[::-1]])
    return [*block, "NEG if b13", *loan[::-1]]


def reuse_carry(gates):
    # The upstream transplant needs matching context on both sides to bind
    # the external bits and choose unused outcome bits in the receiving tape.
    left = locate(gates, ["CX q13 q6", "NEG if b13", "CX q6 q28", "CX q13 q28"]) + 1
    right = locate(gates, ["NEG if b13", "CX q12 q5", "CX q13 q5", "X q29"]) + 1
    window = gates[left - 8:right + 16]
    donor = gates[left - 8:left] + carry_window() + gates[right:right + 16]
    return transplant(window, donor, gates)
