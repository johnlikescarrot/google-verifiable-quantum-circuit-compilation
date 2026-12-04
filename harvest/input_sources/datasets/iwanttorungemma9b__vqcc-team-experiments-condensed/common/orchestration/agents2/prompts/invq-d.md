## Mission invq-d (task invsqrt): trade rotations (and Toffolis) for qubits
Exchange rates: one extra arbitrary rotation costs about 7.3 Toffoli-eq, plus a small increase for every rotation because eps
falls as n_rot grows. One qubit is worth about 28 Toffoli-eq. Design datapaths that **phase intermediate quantities directly
instead of accumulating them**:
- AND a partial-product pair into one ancilla, rotate it, erase it (del_and), instead of summing columns into an accumulator;
- phase low-significance columns immediately with short carry chains;
- rotate subsets of table bits directly.
Count rotations exactly, including the eps penalty. Find the frontier of (Q, mean Toffoli, n_rot) with the exact numerical model.
Note the T-gate option: angles that are odd multiples of 1/8 turn cost 1 T, and Clifford angles are free. Scaling or offsetting
terms to make many rotations Clifford+T is a real lever.
Target Q <= 52 at C <= 1649 (or anything that beats 96,585). Deliver the priced frontier first.
