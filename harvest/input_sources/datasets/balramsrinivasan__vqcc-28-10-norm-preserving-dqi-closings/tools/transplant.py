# Copyright 2026 balramsrinivasan. Licensed under the Apache License, Version 2.0 (see LICENSE).
# Gadget transplant tool for kickmix circuits. Used to put Syed Asad Ali's v13 DQI decoder (Apache-2.0) onto a cheaper,
# functionally equal GF(2^24) closing gadget. Set KICKMIX to the folder holding kickmix*.so.
"""Gadget transplant: replace every exact occurrence of a micro gadget (orig) in a finished .kmb by a functionally equal
micro gadget (patch), mapped onto the same wires. Patch helpers must be wires the orig gadget used (clean over the span);
bits that exist before the gadget map through the orig mapping, every other patch bit gets a fresh index.
usage: transplant.py TARGET.kmb PRE.kmx ORIG.kmx PATCH.kmx OUT.kmb [max_sites]"""
import sys, re, os
sys.path.insert(0, os.environ.get('KICKMIX', '.'))
import kickmix as km
tgt, fpre, forig, fpatch, out = sys.argv[1:6]; maxs = int(sys.argv[6]) if len(sys.argv) > 6 else 10**9
TOK = re.compile(r'^([qb])(\d+)$')
def body(path):
    return [l.split() for l in open(path) if l.strip() and not l.startswith('INFO_TAG')]
pre, orig, patch = body(fpre), body(forig), body(fpatch)
i = 0
while i < len(pre) and pre[i] == orig[i]: i += 1
assert i == len(pre), 'orig does not extend prefix'
j = 0
while j < len(pre) and pre[j] == patch[j]: j += 1
assert j == len(pre)
G0, G1 = orig[len(pre):], patch[len(pre):]
pre_bits = {t for l in pre for t in l if TOK.match(t) and t[0] == 'b'}
orig_q = {t for l in G0 for t in l if TOK.match(t) and t[0] == 'q'}
patch_q = {t for l in G1 for t in l if TOK.match(t) and t[0] == 'q'}
assert patch_q <= orig_q, ('patch uses qubits the orig gadget never touched', patch_q - orig_q)
codes = {}
def code(op): return codes.setdefault(op, len(codes) + 1)
P = bytes(code(l[0]) for l in G0)
tmp = out + '.in.kmx'
km.Circuit.from_file(tgt, format='kmb').to_file(tmp, format='kmx')
seq = bytearray(); maxbit = -1
with open(tmp) as f:
    for l in f:
        if not l.strip() or l.startswith('INFO_TAG'): continue
        seq.append(code(l.split(None, 1)[0]))
        for m in re.finditer(r'\bb(\d+)\b', l): maxbit = max(maxbit, int(m.group(1)))
seq = bytes(seq); sites = []; k = seq.find(P)
while k >= 0 and len(sites) < maxs: sites.append(k); k = seq.find(P, k + len(P))
print('target op lines', len(seq), 'max bit', maxbit, 'sites', len(sites), flush=True)
fresh = [maxbit + 1]; site_set = set(sites); done = 0; skipped = 0
def mapline(l, M, newbits):
    o = []
    for t in l:
        m = TOK.match(t)
        if not m: o.append(t); continue
        if t in M: o.append(M[t]); continue
        assert t[0] == 'b', t
        if t not in newbits: newbits[t] = f'b{fresh[0]}'; fresh[0] += 1
        o.append(newbits[t])
    return ' '.join(o)
outk = out + '.kmx'
with open(tmp) as f, open(outk, 'w') as w:
    idx = 0; it = iter(f)
    for l in it:
        if not l.strip() or l.startswith('INFO_TAG'): w.write(l); continue
        if idx not in site_set: w.write(l); idx += 1; continue
        buf = [l]
        while len(buf) < len(G0):
            x = next(it)
            assert not x.startswith('INFO_TAG'), 'INFO_TAG inside gadget span'
            buf.append(x)
        idx += len(G0)
        M = {}; R = {}; ok = True
        for a, b in zip(G0, buf):
            bt = b.split()
            if len(a) != len(bt): ok = False; break
            for ta, tb in zip(a, bt):
                if TOK.match(ta):
                    if M.setdefault(ta, tb) != tb or R.setdefault(tb, ta) != ta: ok = False; break
                elif ta != tb: ok = False; break
            if not ok: break
        if not ok:
            skipped += 1; w.writelines(buf); continue
        # pre-existing bits must map; gadget-internal orig bits are NOT reused by the patch (fresh instead)
        Mp = {t: v for t, v in M.items() if t[0] == 'q' or t in pre_bits}
        nb = {}
        for a in G1: w.write(mapline(a, Mp, nb) + '\n')
        done += 1
print('replaced', done, 'skipped (operand mismatch)', skipped, 'fresh bits', fresh[0] - maxbit - 1, flush=True)
os.unlink(tmp)
c = km.Circuit.from_file(outk, format='kmx'); st = c.operation_statistics()
c.to_file(out, format='kmb'); os.unlink(outk)
print('OUT', out, 'Q', c.num_qubits, 'static T', st.num_toffoli_like, flush=True)
