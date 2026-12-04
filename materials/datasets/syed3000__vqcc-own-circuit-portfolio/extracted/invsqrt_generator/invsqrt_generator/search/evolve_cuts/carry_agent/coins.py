from pathlib import Path
import sys,itertools,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from scan import run,solve,SRC
def analyze():
  hits=[]
  def vis(row,op,q,b,recent,cm,full):
    if op.name!='HMR' or 8400<=row<=9500:return
    t,=op.qs
    masks={cm:(None,1)}
    for k in sorted(recent,key=recent.get,reverse=True)[:12]:
      for bit in (0,1):
        m=cm&(b.get(k,0) if bit else ~b.get(k,0))
        if m.bit_count()>256:masks.setdefault(m,(k,bit))
    wires=[i for i in range(43) if i!=t]
    for m,(k,bit) in masks.items():
      if m.bit_count()<64: continue
      terms=solve([m]+[q[i]&m for i in wires],q[t]&m)
      if terms is not None:
        hits.append(dict(row=row,t=t,dest=op.bs[0],key=k,val=bit,g=[-1 if x==0 else wires[x-1] for x in terms],p=m.bit_count()/full.bit_count()))
        if k is None:break
  run(32768,47911,vis)
  (HERE/'coin_hits.json').write_text(json.dumps(hits))
  print('Hits:',len(hits),len(set(h['row'] for h in hits)),flush=True)
if __name__=='__main__':analyze()
