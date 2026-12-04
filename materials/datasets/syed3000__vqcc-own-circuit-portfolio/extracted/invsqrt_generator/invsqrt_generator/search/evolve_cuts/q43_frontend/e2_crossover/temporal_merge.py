"""Audit causal phase-payment opportunities before an early inverse-coefficient cut."""
from debts import *
def look(line):
 s,z,base,rec=cut(line);stages={};last={};prev=();pcharts={};last_read={}
 for j,o,p in stream():
  if j==line:break
  if o.name in ('HMR','BIT_INVERT','BIT_STORE0','BIT_STORE1'):
   b=o.bs[0]
   if 25909<=j<=25952 and o.name=='BIT_INVERT' and o.cond is not None:
    last[b]=max(last.get(b,0),last.get(o.cond,0),last_read.get(b,0))
   else:last[b]=j
  if o.cond is not None:last_read[o.cond]=j
  if j<21000 or len(p.g)!=1 or o.name not in ('HMR','CCX','CCZ','CSWAP','PUSH_CONDITION'):continue
  fs=tuple(sorted(set(chart(p.q).values())))
  if fs==prev:continue
  prev=fs;stages[j]=fs
 basis=C([M]+[v for v in set(s+list(z)+V)if v]);raw=basis.g[:]
 for a,b in combinations(raw[1:],2):basis.add(a&b)
 due=sorted(((last.get(b,0),b,t)for b,t in rec.items()),reverse=True);at=0;res=[];prev=set()
 def assess(i):
  nonlocal at
  while at<len(due) and due[at][0]>=i:
   p,b,t=due[at];res.append(dict(end=p,b=b,covered=basis.reduce(t)is not None,rank=len(basis.g)));at+=1
 for i,w in sorted(stages.items(),reverse=True):
  assess(i);ss=set(w);new=ss-prev
  for a in new:
   basis.add(a)
   for b in ss:basis.add(a&b)
  prev=ss
 assess(0);no=[x['b']for x in res if not x['covered']];print('Causal missing',len(no),no,'of',len(rec),'final rank',len(basis.g))
 (HERE/f'temporal_merge_{line}.json').write_text(json.dumps(res,indent=1)+'\n')
if __name__=='__main__':look(int(sys.argv[1]))
