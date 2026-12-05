import sys, glob, json, numpy as np, time
sys.path.insert(0, '/workspaces/dfthc_work/lead2/dqi_fail/tools')
from cfmodel import *
from multiprocessing import Pool
def work(args):
    f, c, vb, pb = args
    z = np.load(f); S = [int(v) for v in z['syndromes'][c]]
    pv = decode_word(S)
    if pv is None: return (f, c, vb, pb, None, None, None)
    em = cf_events(*pv, kind='model'); ef = cf_events(*pv, kind='final')
    strip = lambda e: {k: v for k, v in e.items() if k != 'degs' and v}
    return (f.split('__')[-1], c, vb, pb, len(pv[0]), strip(em), strip(ef))
if __name__ == '__main__':
    tasks = []
    for f in sorted(glob.glob('*batch*.npz')) + sorted(glob.glob('e8-replay*.npz')):
        z = np.load(f)
        for c in range(z['syndromes'].shape[0]):
            tasks.append((f, c, bool(z['value_bad'][c]), bool(z['phase_bad'][c])))
    t = time.time()
    with Pool(12) as p: res = p.map(work, tasks, chunksize=8)
    json.dump(res, open('classify_batches.json', 'w'))
    from collections import Counter
    cnt = Counter()
    for r in res:
        f, c, vb, pb, w, em, ef = r
        bad = vb or pb
        keym = tuple(sorted(k for k in (em or {}) if k != 'term')); keyf = tuple(sorted(k for k in (ef or {}) if k != 'term'))
        cnt[(bad, keym, keyf)] += 1
        if bad or keym or keyf: print(f, c, 'val' if vb else '', 'ph' if pb else '', 'w', w, 'model', em, 'final', ef)
    print(cnt); print('n', len(res), 'sec', time.time() - t)
