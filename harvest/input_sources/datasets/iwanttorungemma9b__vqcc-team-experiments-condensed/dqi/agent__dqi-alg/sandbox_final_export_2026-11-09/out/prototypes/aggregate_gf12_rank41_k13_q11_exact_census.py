#!/usr/bin/env python3
"""Audit and aggregate the exact k=13/qrank-11 four-prefix partition census."""
import argparse, json, math
from pathlib import Path

ROOT=Path('/home/user/work/out')
LOCAL=ROOT/'prototypes/gf12-rank41-k13-q11-exact-partitions'
DEFAULT_REMOTE=ROOT/'modal_rank41_l/0509_snapshot/rank41-k13q11-l-20261109/code/out/parts/parts'
DEFAULT_OUT=ROOT/'prototypes/gf12-rank41-k13-q11-exact-aggregate-current.json'

def expected_prefixes():
    return {(i,j,k,l) for i in range(30) for j in range(i+1,31)
            for k in range(j+1,32) for l in range(k+1,33)}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--remote',type=Path,default=DEFAULT_REMOTE)
    ap.add_argument('--output',type=Path,default=DEFAULT_OUT)
    a=ap.parse_args()
    expected=expected_prefixes();seen={};rows=[];source_counts={}
    for label,root in [('local',LOCAL),('remote',a.remote)]:
        n=0
        for path in sorted(root.glob('part-*-*-*-*.json')):
            d=json.loads(path.read_text())
            key=tuple(d[f'partition_{name}'] for name in ('first','second','third','fourth'))
            assert key in expected and key not in seen,(label,path,key,seen.get(key))
            assert d['partition_support_universe']==math.comb(41-key[3],9),(path,key)
            assert d['exact_compatible_supports']>=0 and d['qrank11_supports']>=0
            seen[key]=label;rows.append(d);n+=1
        source_counts[label]=n
    coverage=sum(r['partition_support_universe'] for r in rows)
    qrank=sum(r['qrank11_supports'] for r in rows)
    exact=sum(r['exact_spectrum_eliminations'] for r in rows)
    compatible=sum(r['exact_compatible_supports'] for r in rows)
    profiles=sum(len(r['compatible_profiles']) for r in rows)
    assert qrank==exact,(qrank,exact)
    assert compatible==profiles,(compatible,profiles)
    complete=(seen.keys()==expected)
    total=math.comb(42,13)
    assert coverage==sum(math.comb(41-p[3],9) for p in seen)
    if complete: assert coverage==total,(coverage,total)
    out={'evidence':'exact partition-level aggregation with uniqueness, support-universe, and compatible-profile checks',
         'status':'complete' if complete else 'partial','partition_files_by_source':source_counts,
         'partitions_completed':len(seen),'partitions_total':len(expected),
         'even_partitions_completed':sum(p[0]%2==0 for p in seen),
         'even_partitions_total':sum(p[0]%2==0 for p in expected),
         'odd_partitions_completed':sum(p[0]%2==1 for p in seen),
         'odd_partitions_total':sum(p[0]%2==1 for p in expected),
         'support_identities_covered':coverage,'support_universe':total,
         'support_coverage_fraction':coverage/total,'qrank11_supports':qrank,
         'exact_spectrum_eliminations':exact,'exact_compatible_supports':compatible,
         'compatible_profile_records':profiles,
         'remaining_partitions':len(expected)-len(seen),
         'scope':'The exact-compatible count is for the scanned support universe only. Complete status requires every four-prefix partition exactly once.'}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out,indent=2))

if __name__=='__main__':main()
