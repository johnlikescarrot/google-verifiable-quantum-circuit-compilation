"""Geremie Yeo's v50 half-cell generator and full-state mirror-site search.

Portable edition. Supply BASE.kmx, OUT.kmx and the published angles.json.
The full finite-domain checks need NumPy 2. The local kmxsim import replaces
the author's research directory. The transformation and fitting data are
those of the published v50 checkpoint.
"""
import hashlib
import sys

import numpy as np

import kmxsim as K  # noqa: E402


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def load_lines(path):
    head, body = [], []
    for raw in open(path):
        s = raw.rstrip("\n")
        if not s.strip():
            continue
        (head if s.startswith("APPEND_TO_REGISTER") or s.startswith("REGISTER") else body).append(s)
    return head, body


def find_extra_rotation(body):
    """index i of the un-routed rotation: `CX qA qB`, `Z_POW qB e`, `CX qA qB` with a tiny angle, outside END."""
    hits = []
    for i in range(1, len(body) - 1):
        t = body[i].split()
        if t[0] != "Z_POW":
            continue
        a, b = body[i - 1].split(), body[i + 1].split()
        if a[0] == "CX" and a == b and a[2] == t[1]:
            units = K.expo_to_units(t[2])
            if units > (1 << 63) or units < (1 << 40):
                dist = min(units, (1 << 64) - units)
                if dist < (1 << 40):
                    hits.append((i, int(a[1][1:]), int(a[2][1:])))
    assert len(hits) == 1, hits
    return hits[0]


def state_hashes(ops, xreg, stops):
    """hash of the full register state (all wires, all inputs, outcomes 0) after ops[:s] for s in stops."""
    nq = K.num_wires(ops)
    sim = K.Sim(nq, "zero", 1)
    sim.load_x(xreg)
    out = {}
    stops = sorted(set(stops))
    pos = 0
    for s in stops:
        for i in range(pos, s):
            sim.apply(ops[i])
        pos = s
        h = hashlib.blake2b(digest_size=12)
        for w in range(nq):
            h.update(sim.Q[w].tobytes())
        out[s] = h.hexdigest()
    return out, sim


def transform(base, out, verbose=True):
    head, body = load_lines(base)
    i_rot, wa, wb = find_extra_rotation(body)             # CX q<wa> q<wb>: hc = q<wa> xor q<wb> (q4, q22)
    # the remainder's bit-0 wire: un-framed by `X w; CX q<wa> w; X w` at the end of the row the rotation sits in
    w0 = None
    j = i_rot
    while j < len(body) - 2:
        a, b, c_ = body[j].split(), body[j + 1].split(), body[j + 2].split()
        if a[0] == "X" and c_ == a and b[0] == "CX" and b[1] == "q%d" % wa and b[2] == a[1]:
            w0 = int(a[1][1:])
            break
        j += 1
    assert w0 is not None
    # insertion point (forward): just before the next op that touches w0
    k = j + 3
    while "q%d" % w0 not in body[k].split()[1:]:
        k += 1
    if verbose:
        print("extra rotation at body line %d: %s | hc = q%d xor q%d | remainder bit 0 on q%d (un-framed at %d), forward insertion before line %d: %s" % (
            i_rot, body[i_rot][:40], wa, wb, w0, j, k, body[k]))
    # mirror point: the op of the undo after which the base's state equals its state before line k
    ops, xreg = K.parse_kmx(base)
    assert len(ops) == len(body)
    target, _ = state_hashes(ops, xreg, [k])
    target = target[k]
    nq = K.num_wires(ops)
    sim = K.Sim(nq, "zero", 1)
    sim.load_x(xreg)
    mirror = None
    for i, op in enumerate(ops):
        sim.apply(op)
        if i + 1 > k + 2000 and sim.Q[w0].any() is np.False_ or (i + 1 > k + 2000 and not sim.Q[w0].any()):
            h = hashlib.blake2b(digest_size=12)
            for w in range(nq):
                h.update(sim.Q[w].tobytes())
            if h.hexdigest() == target:
                mirror = i + 1
                break
    assert mirror is not None, "mirror state not found"
    if verbose:
        print("mirror insertion before line %d: %s" % (mirror, body[mirror]))
    # --- the first tail row reads bit 0 through an affine shortcut (bit 0 = 0): make its lowest cell generic again.
    # forward and mirror both contain  CX s a; CX s w0; CX s w0; CX s a; CX s c  (s = the row's sign wire, a = the
    # operand's lowest wire, c = the first carry wire): the AND between the two pairs was removed by the affine pass,
    # and the carry c is read from w0 afterwards.  Generic form: CCX a w0 c in the middle, the carry read from c,
    # and c (not w0) X-measured at the erase.
    sub = {}                                             # line index -> replacement line
    ins = {}                                             # line index -> lines inserted before it
    anchors = []
    for i in range(k, len(body) - 5):
        t = [body[i + q].split() for q in range(5)]
        if (all(x[0] == "CX" for x in t) and t[0][1] == t[1][1] == t[2][1] == t[3][1] == t[4][1] and
                t[1][2] == t[2][2] == "q%d" % w0 and t[0][2] == t[3][2] and t[4][2] != t[0][2]):
            anchors.append((i, int(t[0][1][1:]), int(t[0][2][1:]), int(t[4][2][1:])))
    assert len(anchors) == 2, anchors
    for (i, sg, a_, c_) in anchors:
        ins[i + 2] = ["CCX q%d q%d q%d" % (a_, w0, c_)]
        # carry uses: `CX q<w0> x` (w0 as a control) until the erase `HMR q<w0> b..` of this row -> control c
        j2 = i + 5
        while not (body[j2].split()[0] == "HMR" and body[j2].split()[1] == "q%d" % w0):
            t = body[j2].split()
            if t[0] == "CX" and t[1] == "q%d" % w0:
                sub[j2] = "CX q%d %s" % (c_, t[2])
            j2 += 1
        t = body[j2].split()
        sub[j2] = "HMR q%d %s" % (c_, t[2])
        if verbose:
            print("generic lowest cell: anchor line %d (sign q%d, operand q%d, carry q%d), erase at line %d" % (i, sg, a_, c_, j2))
    # --- DIV2's leftover wire (= w0 after the tail) is cleared by `CX q<sign> w0` because it equals the tail's first
    # digit; with the literal in R it equals that digit xor hc: two more CX at the clear and at its re-creation.
    sg = anchors[0][1]
    after = {}                                           # line index -> lines inserted after it
    f_clr = next(i for i in range(anchors[0][0], len(body) - 1)
                 if body[i] == "CX q%d q%d" % (sg, w0) and body[i + 1] == "X q%d" % wb)
    m_rec = next(i for i in range(f_clr + 1, len(body))
                 if body[i] == "CX q%d q%d" % (sg, w0) and body[i - 1] == "X q%d" % wb)
    after[f_clr] = ["CX q%d q%d" % (wa, w0), "CX q%d q%d" % (wb, w0)]
    after[m_rec] = ["CX q%d q%d" % (wb, w0), "CX q%d q%d" % (wa, w0)]
    if verbose:
        print("leftover: forward clear at line %d, mirror re-creation at line %d" % (f_clr, m_rec))
    new = []
    for i, ln in enumerate(body):
        if i in (i_rot - 1, i_rot, i_rot + 1):
            continue
        if i == k:
            new += ["CX q%d q%d" % (wb, w0), "CX q%d q%d" % (wa, w0)]
        if i == mirror:
            new += ["CX q%d q%d" % (wa, w0), "CX q%d q%d" % (wb, w0)]
        new += ins.get(i, [])
        new.append(sub.get(i, ln))
        new += after.get(i, [])
    with open(out, "w") as f:
        for ln in head + new:
            f.write(ln + "\n")
    return dict(rot=i_rot, wa=wa, wb=wb, w0=w0, fwd=k, mirror=mirror)


def set_angles(path, angles_json):
    """write the stored Z_POW exponents (in file order) into the circuit: the re-fitted angles of the LP."""
    import json
    exps = json.load(open(angles_json))["z_pow_exponents"]
    lines = open(path).read().split("\n")
    k = 0
    for i, ln in enumerate(lines):
        t = ln.split()
        if t and t[0] == "Z_POW":
            lines[i] = "Z_POW %s %s" % (t[1], exps[k])
            k += 1
    assert k == len(exps), (k, len(exps))
    open(path, "w").write("\n".join(lines))


if __name__ == "__main__":
    base, out = sys.argv[1], sys.argv[2]
    info = transform(base, out)
    if len(sys.argv) > 3:                      # apply_best.py BASE OUT ANGLES.json : also the re-fitted angles
        set_angles(out, sys.argv[3])
    print("base sha256 %s" % sha(base))
    print("out  sha256 %s" % sha(out))
    ops, xreg = K.parse_kmx(out)
    for mode in ("rand", "zero", "one"):
        r = K.check(ops, xreg, outcomes=mode, seed=1, verbose=False)
        print(mode, "x_ok", r["x_ok"], "dirty", len(r["dirty"]), "bad", r["bad"], "min_margin", r["min_margin"], "toffoli %.3f" % r["toffoli"],
              "nrot", r["nrot"], "t", r["t"], "wires", r["num_qubits"], "ops", r["num_ops"])
