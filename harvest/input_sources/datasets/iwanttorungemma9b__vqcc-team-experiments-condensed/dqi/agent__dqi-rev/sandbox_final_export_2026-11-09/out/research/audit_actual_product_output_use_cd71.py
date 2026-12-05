"""Trace actual syndrome output words, not the multiplier's CCX scratch targets."""
import collections, json, lzma, re
from pathlib import Path
LOC=Path('/home/user/work/out/research/cd71_unextract.heads_located.jsonl')
STREAM=Path('/home/user/work/bundle/dqi_sections_cd71/unextract.kmx.xz')
rows=[json.loads(l) for l in LOC.open()]
rows=[r for r in rows if r['T']==99 and len(r['work_qubits'])==24 and r['tgt'].startswith('S')]
by_end={r['end']-1:r for r in rows}
qre=re.compile(r'\bq(\d+)\b')
active={}; results=[]
def finish(k,state,kind,line,text,qubits):
 r=state['row']; results.append({'target':r['tgt'],'head':r['head'],'start':r['start'],'end':r['end'],'first_use_kind':kind,'line':line,'gate':text,'touched_output_qubits':sorted(qubits)})
with lzma.open(STREAM,'rt') as f:
 for n,line in enumerate(f,1):
  p=line.split(); op=p[0] if p else ''; qs=[int(x) for x in qre.findall(line)]
  done=[]
  for key,s in active.items():
   taint=s['taint']; touched=set()
   if op=='CX' and len(qs)>=2:
    c,t=qs[:2]
    if c in taint: touched.add(c);taint.add(t)
    if t in taint: touched.add(t)
   elif op=='SWAP' and len(qs)>=2:
    a,b=qs[:2]
    if a in taint or b in taint:
     touched|={q for q in (a,b) if q in taint}
     aa,bb=a in taint,b in taint
     if aa!=bb:taint.discard(a);taint.discard(b);taint.add(b if aa else a)
   elif op=='CCX' and len(qs)>=3:
    a,b,t=qs[:3]; controls={a,b}&taint
    if controls or t in taint:
     touched|=controls|({t} if t in taint else set())
     # The first nonlinear contact can alter or consume the output function.
     finish(key,s,'CCX_control' if controls else 'CCX_target',n,line.rstrip(),touched);done.append(key)
   elif op in ('CCZ','CSWAP') and len(qs)>=3:
    used=set(qs[:3])&taint
    if used:finish(key,s,op,n,line.rstrip(),used);done.append(key)
   elif op in ('HMR','R') and qs:
    used=set(qs)&taint
    if used:
     finish(key,s,'measurement_before_nonlinear',n,line.rstrip(),used)
     taint.difference_update(used)
     if not taint:done.append(key)
  for k in done:active.pop(k,None)
  if n in by_end:
   r=by_end[n];word=int(r['tgt'][1:]);out=set(range(12*word,12*(word+2)))
   active[r['start']]={'row':r,'taint':out}
for k,s in active.items():
 results.append({'target':s['row']['tgt'],'head':s['row']['head'],'start':s['row']['start'],'end':s['row']['end'],'first_use_kind':'section_end_without_contact','line':None,'gate':None,'touched_output_qubits':sorted(s['taint'])})
counts=collections.Counter(r['first_use_kind'] for r in results)
out={'summary':{'located_blocks':len(rows),'completed':len(results),'first_output_use':dict(counts)},'blocks':results}
Path(__file__).with_name('actual_product_output_use_cd71.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out['summary'],indent=2))
print('first five',json.dumps(results[:5],indent=2))
