"""splice.py BASE.kmx OUT.kmx [ABS_START ABS_END_EXCL REPLACEMENT.kmx EXPECTED_ORIG_SHA]... : replace absolute 1-based line ranges."""
import sys, hashlib
base, out = sys.argv[1], sys.argv[2]; a = sys.argv[3:]
edits = sorted([(int(a[i]), int(a[i+1]), a[i+2], a[i+3]) for i in range(0, len(a), 4)])
for (s0, e0, _, _), (s1, _, _, _) in zip(edits, edits[1:]): assert e0 <= s1, 'overlapping edits'
fo = open(out, 'w'); ei = 0; h = None
for ln, line in enumerate(open(base), 1):
    if ei < len(edits) and ln == edits[ei][0]: h = hashlib.sha256()
    if h is not None:
        h.update(line.encode())
        if ln == edits[ei][1] - 1:
            got = h.hexdigest(); s, e, rep, exp = edits[ei]
            assert got == exp, f'orig segment hash mismatch at {s}: {got} != {exp}'
            fo.write(open(rep).read() if open(rep).read().endswith('\n') else open(rep).read() + '\n'); h = None; ei += 1
        continue
    fo.write(line)
fo.close(); assert ei == len(edits), 'not all edits applied'; print('applied', ei, 'edits')
