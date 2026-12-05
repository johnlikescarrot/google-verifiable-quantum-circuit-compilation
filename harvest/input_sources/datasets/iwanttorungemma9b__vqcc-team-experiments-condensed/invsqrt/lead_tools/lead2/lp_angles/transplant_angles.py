"""transplant_angles.py SRC_ANGLES.kmb BASE_V11.kmb TARGET.kmb OUT.kmb : copy the 41 non-Clifford Z_POW angles of SRC onto TARGET.
Checks that BASE (95621d7e) and SRC differ only in those 41 angle values, and that TARGET has the same 41 rotation wires in order
(feature lines identical to BASE's). Lead tool."""
import sys, io
from fractions import Fraction
import kickmix as km
def kmx(p):
    s = io.StringIO(); km.Circuit.from_file(p, format='kmb').to_file(s, format='kmx'); return s.getvalue().splitlines()
src, base, tgt, out = sys.argv[1:5]
S, B, T = kmx(src), kmx(base), kmx(tgt)
def rot(L): return [(i, l) for i, l in enumerate(L) if l.startswith('Z_POW') and Fraction(l.split()[2]) % Fraction(1, 4)]
rs, rb, rt = rot(S), rot(B), rot(T)
assert len(rs) == len(rb) == len(rt) == 41, (len(rs), len(rb), len(rt))
diff = [i for i in range(len(S)) if S[i] != B[i]] if len(S) == len(B) else None
assert diff is not None and set(diff) <= {i for i, _ in rs}, 'SRC differs from BASE outside rotation angles'
for (_, a), (_, b), (_, c) in zip(rs, rb, rt):
    assert a.split()[1] == b.split()[1] == c.split()[1], (a, b, c)   # same wire
    assert b.split()[2] == c.split()[2], (b, c)                       # TARGET carries BASE's angle
new = list(T)
for (_, a), (it, _) in zip(rs, rt): new[it] = a
km.Circuit('\n'.join(new) + '\n').to_file(out, format='kmb')
print('changed', sum(1 for x, y in zip(T, new) if x != y), 'lines; base->src diff lines', len(diff))
