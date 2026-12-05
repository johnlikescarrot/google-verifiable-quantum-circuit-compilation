"""Recover the ordered z-cache phase plan from an emitted angle_k .kmb: track cache contents only through cache
AND computes (CCX into a z slot q120..q127 whose controls are z bits / cache slots) and HMR erasures; CX edits of slots are
transient operand formation (always undone) and are ignored. A phase = the cache set seen at consecutive product CCXs."""
import sys, json
import kickmix as km
c = km.Circuit.from_file(sys.argv[1]); lines = str(c).splitlines()
mask = {i: 1 << i for i in range(4)}  # selection z bits
live = {}
phases = []; cur = None
for ln in lines:
    p = ln.split()
    if not p: continue
    qs = [int(x[1:]) for x in p[1:] if x.startswith('q')]
    if p[0] == 'CCX':
        a, b, t = qs
        if t >= 120 and (a < 4 or a in live) and (b < 4 or b in live) and t not in live:
            live[t] = (mask[a] if a < 4 else live[a]) | (mask[b] if b < 4 else live[b])
        elif 11 <= t <= 50:
            s = sorted(live.values())
            if s != cur: phases.append(s); cur = s
    elif p[0] == 'HMR' and qs[0] in live:
        del live[qs[0]]
json.dump({'phases': phases}, open(sys.argv[2], 'w')); print(sys.argv[1], phases)
