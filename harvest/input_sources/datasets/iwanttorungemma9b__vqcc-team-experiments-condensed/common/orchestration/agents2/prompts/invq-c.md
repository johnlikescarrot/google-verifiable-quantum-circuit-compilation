## Mission invq-c (task invsqrt): exponent handling without a wide de-normalization
The result y = 2^-e * g(m), with x = 4^e m and m in [1,4), needs about 25 significant bits at an absolute position that moves with
e (0..10). The public design pays for this with normalization CSWAPs, a retained flag q23, packed exponent flags, and high/low phase
routers that steer bits to rotations. Find the qubit-cheapest exact way to handle the exponent. Candidates:
(i) unary vs 4-bit binary shift count; (ii) in-place normalization shift, with reversal by recomputation instead of storage;
(iii) phasing BEFORE de-normalization with e-dependent rotation routing (swap the bit, not the word); (iv) splitting x into
octave classes that share one datapath through relabelling; (v) any table that absorbs part of the scale.
Then build a COMPLETE circuit around your best exponent scheme: any datapath, the public one adapted is fine. Measure the qubits it
frees. Deliver a reusable module plus its exact price (qubits saved, Toffoli delta), because the other qubit lines will want it.
Target: a full circuit with Q <= 56 at C <= 1600, or any cost < 96,585.
