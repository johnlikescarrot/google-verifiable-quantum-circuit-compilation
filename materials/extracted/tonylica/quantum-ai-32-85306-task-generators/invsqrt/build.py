"""Build the released 32.85306 Invsqrt circuit from its native v90 KMX source."""

import argparse
import hashlib
import io
import json
from pathlib import Path

import kickmix

from carry import reuse_carry
from divider import rewrite_divider
from lend29 import locate

SOURCE = Path(__file__).resolve().parent
RELEASE_SHA256 = "68eb8c13ebc75c5e443ed5a8c6357c2c77e6676c499ed1324108bf025faf1489"


def repair_measurement(gates):
    """Replace the b100 conditional product path with five conditional CZs."""
    measurement = locate(gates, ["HMR q38 b100", "CX q14 q12", "CX q36 q12",
                                 "CX q36 q13", "CCX q12 q13 q29 if b100"])
    product = locate(gates, ["CCX q13 q14 q29", "CX q29 q30", "CX q29 q31", "CCX q11 q29 q32"])
    if product <= measurement or any("b1800" in line.split() for line in gates):
        raise ValueError("Unexpected lifetime for the saved measurement bit")
    # b100 controls the old product path. Save its outcome before clearing it.
    saved = ["BIT_STORE0 b1800", "BIT_STORE1 b1800 if b100", "BIT_STORE0 b100"]
    immediate = [f"CZ q{a} q{b} if b1800" for a in (12, 13) for b in (14, 36)]
    # The fifth pair is available only after q29 receives the q13*q14 product.
    return (gates[:measurement + 1] + saved + immediate + gates[measurement + 1:product + 3]
            + ["CZ q12 q29 if b1800"] + gates[product + 3:])


def build_circuit():
    base = (SOURCE / "base_v90.kmx").read_text(encoding="ascii").splitlines()
    angles = json.loads((SOURCE / "angles.json").read_text(encoding="ascii"))["z_pow_exponents"]
    gates = repair_measurement(reuse_carry(rewrite_divider(base, angles)))
    return kickmix.Circuit("\n".join(gates) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_file", metavar="OUTPUT_FILE", type=Path)
    args = parser.parse_args()
    output = io.BytesIO()
    build_circuit().to_file(output, format="kmb")
    data = output.getvalue()
    digest = hashlib.sha256(data).hexdigest()
    if digest != RELEASE_SHA256:
        raise ValueError(f"Generated Invsqrt SHA-256 {digest} differs from the release")
    args.output_file.write_bytes(data)
    print(f"{digest}  {args.output_file}")


if __name__ == "__main__":
    main()
