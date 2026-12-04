"""Verify the proposed phase rewrite on the entire legal invsqrt domain."""
import sys,numpy as np,json
sys.path.insert(0,'tools/vqcc-tools-main/scripts');import qhdl_bitsim as b
ops,head,xq,nq=b.load('inv.kmx');anchor=28357;info=json.load(open('t_three_candidate.json'));p=tuple(info['product']);corr=info['corrections'];loc={}
for i,a,c,u in corr:loc.setdefault(i,[]).append((a,c,u))
loc.setdefault(p[0],[]);loc.setdefault(anchor,[])
results=[]
for seed in [7,101,12345]:
 s=b.BitSim(ops,num_qubits=nq,x_qubits=xq,outcome=seed);lo=np.zeros(s.W,np.uint64);hi=lo.copy();target=None;condition=None;bad=False
 def snap(i,s):
  global lo,hi,target,condition,bad
  a=s._bit(2190).copy()
  if condition is None:condition=a
  if s.act is not None or not np.array_equal(condition,a):bad=True;return
  if i==anchor:
   x,y,z=[s.q[j]&a for j in (18,24,22)];target=(x&y)^(x&z)^(y&z)
  if i==p[0]:
   v=s.q[p[1]]&s.q[p[2]]&a;hi^=lo&v;lo^=v
  for j,k,u in loc[i]:
   v=a if j==-1 else s.q[j]&a
   if k!=-1:
    if u&1:hi^=v&s.q[k]
   else:
    if u&1:hi^=lo&v;lo^=v
    if u&2:hi^=v
 s.run(stop=max(loc)+1,snaps=sorted(loc),on_snap=snap)
 low=int(np.bitwise_count(lo^target).sum());high=int(np.bitwise_count(hi).sum());r={'seed':seed,'rows':s.n,'low_mismatch':low,'high_mismatch':high,'condition_stable':not bad};print(r,flush=True);results.append(r);json.dump(results,open('t_three_check.json','w'))
 if low or high or bad:break
