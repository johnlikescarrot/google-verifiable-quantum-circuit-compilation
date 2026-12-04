"""Compose independently certified carry caches on top of HMR retiming."""
from pathlib import Path
from bisect import bisect_right
import argparse,json,hashlib,re
import kickmix as km
W=Path('/workspaces/dfthc_work/sol_inv2')
p=argparse.ArgumentParser();p.add_argument('--name',default='hmr_carry_cache_v1');p.add_argument('--certificate',default='out/analysis/measurement_phase_cache_selected_certificates.json');a=p.parse_args()
certificate=json.loads((W/a.certificate).read_text())
assert certificate['full_domain'] and certificate['inputs']==3133452 and not certificate['rejected']
records=certificate['certified'];ls=(W/certificate['source']).read_text().splitlines()
contexts=[()];stack=[];uses=[[] for _ in range(62)]
for n,line in enumerate(ls,1):
 ps=line.split()
 for v in ps:
  if re.fullmatch(r'q\d+',v):uses[int(v[1:])].append(n)
 if ps[0]=='PUSH_CONDITION':stack.append(n)
 elif ps[0]=='POP_CONDITION':stack.pop()
 contexts.append(tuple(stack))
maxbit=max(int(v) for line in ls for v in re.findall(r'\bb(\d+)\b',line))
before={};after={};replace={};spans=[]
def phase(term,bit=None):
 # Boolean idempotence also handles a repeated third wire in an affine term.
 term=sorted(set(term));assert len(term)<=2
 text=' '.join([['NEG','Z','CZ'][len(term)]]+[f'q{j}' for j in term])
 return text+(f' if b{bit}' if bit is not None else '')
for j,r in enumerate(records):
 start,end=r['origin'],r['end'];old=r['origin_wire'];route=r.get('route',{})
 initial=route.get('initial',r['cache']);final=route.get('final',r['cache'])
 assert contexts[start-1]==contexts[end]
 assert contexts[r['phase']-1][:len(contexts[start-1])]==contexts[start-1]
 ps=ls[start-1].split();assert ps[0]=='HMR' and ps[1]==f'q{old}' and 'if' not in ps
 oldbit=int(ps[2][1:]);fresh=maxbit+1+j;r['fresh_cleanup_bit']=fresh
 assert start not in replace
 replace[start]=[f'SWAP q{old} q{initial}',ls[start-1],f'Z q{initial} if b{oldbit}']
 phase_ps=ls[r['phase']-1].split();assert phase_ps[0]=='CCZ'
 suffix=' '+' '.join(phase_ps[phase_ps.index('if'):]) if 'if' in phase_ps else ''
 if 'phase_terms' in r:
  # The routed/quadratic screen can certify the complete target CCZ as a
  # quadratic polynomial in the live wires, including the retained cache.
  body=[phase(term) for term in r['phase_terms']]
 else:
  body=[phase([r['cache'],r['third']])]
  body += [phase(term+[r['third']]) for term in r['linear_terms']]
 assert r['phase'] not in replace
 replace[r['phase']]=[line+suffix for line in body]
 cleanup=[f'HMR q{final} b{fresh}']+[phase(term,fresh) for term in r['cleanup_terms']]
 after.setdefault(end,[]).extend(cleanup)
 current=initial;point=start
 for move in route.get('moves',[]):
  assert current==move['old']
  assert contexts[start-1][:len(contexts[move['after']])]==contexts[move['after']]
  after.setdefault(move['after'],[]).append(f'SWAP q{move["old"]} q{move["new"]}')
  # The source must never contact the cache before its next routing point.
  assert not any(point<n<=move['after'] for n in uses[current])
  spans.append((point,move['after'],current,j));current=move['new'];point=move['after']
 assert current==final
 assert not any(point<n<=end for n in uses[current])
 spans.append((point,end,current,j))
for k,(start,end,wire,j) in enumerate(spans):
 for start2,end2,wire2,j2 in spans[k+1:]:
  assert j==j2 or wire!=wire2 or max(start,start2)>min(end,end2),('cache collision',j,j2,wire)
out=[];mapping={}
for n,line in enumerate(ls,1):
 out+=replace.get(n,[line]);out+=after.get(n,[]);mapping[n]=len(out)
dest=W/'out/candidates'/a.name;dest.mkdir(exist_ok=False)
c=km.Circuit('\n'.join(out));assert c.num_qubits==62
c.to_file(str(dest/'invsqrt.kmb'),format='kmb');c.to_file(str(dest/'invsqrt.kmx'),format='kmx')
sha=hashlib.sha256((dest/'invsqrt.kmb').read_bytes()).hexdigest()
proof=dict(evidence='partial-check',source=certificate['source'],source_sha256=hashlib.sha256((W/certificate['source']).read_bytes()).hexdigest(),
 certificate=a.certificate,records=records,qubits=c.num_qubits,sha256=sha,
 expected_mean_toffoli_saving=sum(r['removed_mean'] for r in records),
 original_to_new=mapping,recovery_actual_boundary=mapping[16283],rotations_changed=False)
(dest/'parameters.json').write_text(json.dumps(proof,indent=2))
(dest/'PROVENANCE.md').write_text(f'''# Retained-carry phase repair after terminal-measurement retiming

Built by `out/tools/build_measurement_phase_cache.py`.
SHA-256: `{sha}`. Parent source: `{certificate['source']}`.

At {len(records)} old HMRs, swap the measured value f into a known-zero cache, HMR
the now-zero original wire to obtain the old random result m, and apply
Z(cache) if m. This has exactly the original Kraus phase (-1)^(mf) while
retaining f coherently. A later CCZ(a,b,c) is replaced by CZ(cache,c) and
Clifford affine corrections using a*b = f XOR L. Erase the cache with HMR
and an exact quadratic representation of f in surviving quantum values.

Every identity and clean cache is certified over all 3,133,452 inputs and
every independent HMR outcome by `{a.certificate}`. Source-structural
checks preserve scopes, exclude any intervening cache contact, and prevent
overlapping cache lifetimes on one physical wire. The removed CCZs have exact total expected cost
{proof['expected_mean_toffoli_saving']} Toffolis. Added gates and measurements
are Clifford. The 41 arbitrary rotations and features are unchanged.

Official two-salt full-domain verification pending. No new gain claimed yet.
''')
print(json.dumps(dict(name=a.name,sha256=sha,qubits=c.num_qubits,removed_mean=proof['expected_mean_toffoli_saving'],records=len(records)),indent=2))
