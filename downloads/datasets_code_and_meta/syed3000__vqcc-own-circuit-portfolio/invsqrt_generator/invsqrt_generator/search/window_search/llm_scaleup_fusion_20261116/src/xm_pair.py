# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact whole-circuit XMSim comparison of two separately written Q43 circuits (kmx or kmb), coupling the k-th HMR of
A with the k-th HMR of B (same uniform outcome). usage: xm_pair.py A B out.json"""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kmscan import parse_kmx  # noqa: E402
from splice import exact_equivalent_coupled  # noqa: E402


def load(p):
    if p.endswith('.kmb'):
        import kickmix as km
        t = tempfile.mktemp(suffix='.kmx'); km.Circuit.from_file(p).to_file(t, format='kmx'); p = t
    return [o for o in parse_kmx(p)]


A, Bc = load(sys.argv[1]), load(sys.argv[2])
ha = [o for o in A if o.name == 'HMR']; hb = [o for o in Bc if o.name == 'HMR']
assert len(ha) == len(hb), (len(ha), len(hb))
nb = 1 + max([b for op in A + Bc for b in op.bs] + [op.cond for op in A + Bc if op.cond is not None])
ok, rep = exact_equivalent_coupled(A, Bc, list(zip(ha, hb)), nb)
rep.update(a=sys.argv[1], b=sys.argv[2], exact_equivalent=ok, hmr=len(ha))
json.dump(rep, open(sys.argv[3], 'w'), indent=1); print(json.dumps(rep))
