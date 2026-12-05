"""Reuse the full-domain symbolic basis engine to certify screened relations.

Only zero exact BDD/tensor differences count as certificates. Replacing a
CCX target toggle or CCZ phase by an equal Boolean function preserves the
state coherently, including on superpositions, in each classical branch.
"""
from pathlib import Path
import argparse, json

W=Path('/workspaces/dfthc_work/sol_inv2')
p=argparse.ArgumentParser()
p.add_argument('--screen',default='out/analysis/affine_toffoli_screen.json')
p.add_argument('--tag',default='affine_toffoli')
p.add_argument('--full',action='store_true')
a=p.parse_args()
screen=json.loads((W/a.screen).read_text())
records={r['line']:r for r in screen['records']}
s=(W/'out/tools/check_hmr_tail_hoist_exact.py').read_text()
s=s.replace("p.add_argument('--full',action='store_true');", "p.add_argument('--full',action='store_true');")
s=s.replace("out/candidates/hmr_tail_hoist_v1/invsqrt.kmx",screen['source'])
s=s.replace("if n==16283:checks['q43_restore']", "if False:checks['q43_restore']")
s=s.replace('expire={}', '''for relation in records.values():
 for term in relation.get('terms',[]):
  if isinstance(term,str) and term.startswith('b'):
   bit=int(term[1:]);last[bit]=max(last.get(bit,0),relation['line'])
expire={}''')
helper='''
certified=[]; rejected=[]
def certify_relation(n, line, cond):
 r=records.get(n)
 if r is None:return
 assert line==r['instruction']
 u,v,z=[int(t[1:]) for t in line.split() if t.startswith('q')]
 wanted=product(q[u],merge(q[v],q[z]) if r['op']=='CSWAP' else q[v]); actual={}
 if r['op']=='CCX_ERASE':wanted=merge(wanted,q[z])
 if r['op']=='CCZ_QUADRATIC':
  wanted=product(wanted,q[z])
  for term in r['terms']:
   value={1:M}
   for wire in term:value=product(value,q[wire])
   actual=merge(actual,value)
 else:
  for term in r['terms']:
   value={1:M} if term=='1' else q[int(term[1:])] if term[0]=='q' else {b.get(int(term[1:]),0):M}
   actual=merge(actual,value)
 w=same(weighted(wanted,cond),weighted(actual,cond))
 result=dict(r, exact_inputs=N, all_independent_outcomes=True, witness=w)
 (certified if w is None else rejected).append(result)
 print('CERTIFIED' if w is None else 'REJECTED',result,flush=True)
'''
s=s.replace('for n,line in source:\n p=line.split();op=p[0];cond=stack[-1]',helper+'\nfor n,line in source:\n p=line.split();op=p[0];cond=stack[-1]')
s=s.replace(" ids=[int(v[1:]) for v in p[1:] if v.startswith('q') and v[1:].isdigit()]\n", " ids=[int(v[1:]) for v in p[1:] if v.startswith('q') and v[1:].isdigit()]\n certify_relation(n,line,cond)\n")
s=s.replace("if (live_mask.bit_count()==62 and lastmask.bit_count()<62) or n in selected:","if False:")
s=s.replace('out/analysis/hmr_tail_hoist_',f'out/analysis/{a.tag}_')
s+='''
result=dict(evidence='partial-check',full_domain=a.full,inputs=N,source=a.source,
 scope='exact Boolean identities in every independent HMR branch',
 certified=certified,rejected=rejected)
(W/f'out/analysis/{relation_tag}_certificates.json').write_text(json.dumps(result,indent=2))
print('RELATIONS_DONE',len(certified),len(rejected),flush=True)
'''
import sys
sys.argv=[sys.argv[0],'--source',screen['source'],'--tag',a.tag]+(['--full'] if a.full else [])
exec(compile(s,'exact_relation_engine','exec'),dict(records=records,relation_tag=a.tag))
