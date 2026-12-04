"""Certify retained-measurement phase identities on every x and outcome."""
from pathlib import Path
import argparse,json,sys
W=Path('/workspaces/dfthc_work/sol_inv2')
p=argparse.ArgumentParser();p.add_argument('--screen',default='out/analysis/measurement_phase_cache_screen.json');p.add_argument('--tag',default='measurement_phase_cache');p.add_argument('--full',action='store_true');a=p.parse_args()
data=json.loads((W/a.screen).read_text());records=data['records'];tag=a.tag
s=(W/'out/tools/check_hmr_tail_hoist_exact.py').read_text()
s=s.replace('out/candidates/hmr_tail_hoist_v1/invsqrt.kmx',data['source'])
s=s.replace("if n==16283:checks['q43_restore']", "if False:checks['q43_restore']")
s=s.replace('def collect():','cached_functions={}\nrelation_errors={j:[] for j in range(len(cache_records))}\ndef collect():')
s=s.replace('global bdd,q,b,stack,peak_live','global bdd,q,b,stack,peak_live,cached_functions')
s=s.replace(' q=[{move(g):v', ' cached_functions={j:{move(g):v for g,v in d.items() if g} for j,d in cached_functions.items()}\n q=[{move(g):v')
helper='''
origin_records={};phase_records={};end_records={};move_records={}
for j,r in enumerate(cache_records):
 origin_records.setdefault(r['origin'],[]).append(j)
 phase_records.setdefault(r['phase'],[]).append(j)
 end_records.setdefault(r['end'],[]).append(j)
 for move in r.get('route',{}).get('moves',[]):move_records.setdefault(move['after'],[]).append((j,move))
def report_relation(j,kind,actual,expected):
 w=same(actual,expected)
 if w is not None:relation_errors[j].append(dict(kind=kind,witness=w))
def polynomial(terms):
 result={}
 for term in terms:
  value={1:M}
  for wire in term:value=product(value,q[wire])
  result=merge(result,value)
 return result
def cache_before(n,cond):
 for j in origin_records.get(n,[]):
  r=cache_records[j];route=r.get('route',{});slot=route.get('initial',r['cache'])
  report_relation(j,'initial_cache_zero',weighted(q[slot],cond),{})
  cached_functions[j]=weighted(q[r['origin_wire']],cond)
 for j in phase_records.get(n,[]):
  r=cache_records[j]
  if 'phase_terms' in r:
   ids=[int(v[1:]) for v in source_line_map[n].split() if v.startswith('q')]
   actual=polynomial([ids]);expected={}
   for term in r['phase_terms']:
    value={1:M}
    for wire in term:value=product(value,cached_functions[j] if wire==r['cache'] else q[wire])
    expected=merge(expected,value)
   actual=weighted(actual,cond);expected=weighted(expected,cond)
  else:
   u,v=r['pair'];actual=weighted(product(q[u],q[v]),cond)
   expected=weighted(merge(cached_functions[j],polynomial(r['linear_terms'])),cond)
  report_relation(j,'phase_product_affine',actual,expected)
  report_relation(j,'phase_cache_slot_zero_in_source',weighted(q[r['cache']],cond),{})
def cache_after(n):
 for j,move in move_records.get(n,[]):
  # Both swapped source wires are globally zero, making routing coherent
  # even outside the branch in which the cache was populated.
  report_relation(j,'route_old_zero',q[move['old']],{})
  report_relation(j,'route_new_zero',q[move['new']],{})
 for j in end_records.get(n,[]):
  r=cache_records[j];cond=stack[-1];slot=r.get('route',{}).get('final',r['cache'])
  report_relation(j,'cleanup_slot_zero_in_source',weighted(q[slot],cond),{})
  report_relation(j,'quadratic_cleanup',cached_functions[j],weighted(polynomial(r['cleanup_terms']),cond))
  print('CACHE_CERTIFIED' if not relation_errors[j] else 'CACHE_REJECTED',j,r['origin'],r['phase'],relation_errors[j],flush=True)
  del cached_functions[j]
'''
s=s.replace('live_mask=(1<<22)-1',helper+'\nlive_mask=(1<<22)-1')
s=s.replace(" ids=[int(v[1:]) for v in p[1:] if v.startswith('q') and v[1:].isdigit()]\n", " ids=[int(v[1:]) for v in p[1:] if v.startswith('q') and v[1:].isdigit()]\n cache_before(n,cond)\n")
s=s.replace(' for bit in expire.get(n,[]):',' cache_after(n)\n for bit in expire.get(n,[]):')
s=s.replace("if (live_mask.bit_count()==62 and lastmask.bit_count()<62) or n in selected:","if False:")
s=s.replace('out/analysis/hmr_tail_hoist_',f'out/analysis/{tag}_')
s+='''
certified=[];rejected=[]
for j,r in enumerate(cache_records):
 result=dict(r,errors=relation_errors[j])
 (rejected if relation_errors[j] else certified).append(result)
(W/f'out/analysis/{cache_tag}_certificates.json').write_text(json.dumps(dict(
 evidence='partial-check',full_domain=a.full,inputs=N,
 scope='all independent HMR outcomes; exact retained-function and quadratic phase identities',
 source=cache_source,certified=certified,rejected=rejected),indent=2))
print('CACHE_DONE',len(certified),len(rejected),flush=True)
'''
sys.argv=[sys.argv[0],'--source',data['source'],'--tag',tag]+(['--full'] if a.full else [])
exec(compile(s,'exact_measurement_cache_engine','exec'),dict(cache_records=records,cache_tag=tag,cache_source=data['source'],source_line_map=dict(enumerate((W/data['source']).read_text().splitlines(),1))))
