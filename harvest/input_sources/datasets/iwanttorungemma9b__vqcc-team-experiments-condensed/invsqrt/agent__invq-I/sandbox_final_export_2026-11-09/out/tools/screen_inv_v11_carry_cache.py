"""Retain soon-measured carries in newly free wires to avoid phase CCZs.

SWAP the measured value into a clean cache, measure the now-zero original
wire, and apply Z(cache) under that result to preserve its exact Kraus phase.
If a subsequent CCZ product is affine in the cached value and surviving data,
it becomes Clifford. Finally erase the cache with a quadratic phase identity.
"""
from pathlib import Path
from bisect import bisect_right
import argparse,json,re,itertools,time,sys
import numpy as np
W=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(W/'bundle/inv_solb/tools'))
from compress_lookup import GF
p=argparse.ArgumentParser();p.add_argument('--source',default='out/analysis/inv_v11/invsqrt.kmx');p.add_argument('--tag',default='measurement_phase_cache');p.add_argument('--profile',default='out/analysis/inv_v11/liveness_full.json');p.add_argument('--costs',default='out/analysis/inv_v11/expected_gate_costs.json');p.add_argument('--samples',type=int,default=16384);p.add_argument('--span',type=int,default=120);p.add_argument('--route',action='store_true');p.add_argument('--quadratic',action='store_true');p.add_argument('--branch-slots',action='store_true');a=p.parse_args()
source=a.source;ls=(W/source).read_text().splitlines()
ops=[];ctx=[()];stack=[];uses=[[] for _ in range(62)]
for n,line in enumerate(ls,1):
 ps=line.split();op=ps[0];ids=[int(v[1:]) for v in ps if re.fullmatch(r'q\d+',v)]
 ops.append((op,ids,tuple(stack)))
 for j in ids:uses[j].append(n)
 if op=='PUSH_CONDITION':stack.append(n)
 elif op=='POP_CONDITION':stack.pop()
 ctx.append(tuple(stack))
profile=json.loads((W/a.profile).read_text())['profile']
pn=[0]+[v[0] for v in profile];pm=[(1<<22)-1]+[int(v[1],16) for v in profile]
def cache_slot(start,end,excluded,zero_mask=None):
 live=pm[bisect_right(pn,start-1)-1]
 for j in range(62):
  if j in excluded or (not(zero_mask>>j&1) if zero_mask is not None else live>>j&1):continue
  ix=bisect_right(uses[j],start-1)
  if ix==len(uses[j]) or uses[j][ix]>end:return j
 return None
def next_use(j,boundary):
 ix=bisect_right(uses[j],boundary)
 return uses[j][ix] if ix<len(uses[j]) else len(ls)+1
def live_at(boundary):return pm[bisect_right(pn,boundary)-1]
def route_cache(start,end,origin_scope,excluded,phase):
 before=live_at(start-1)
 choices=[j for j in range(62) if j not in excluded and not(before>>j&1)]
 if not choices:return None
 initial=max(choices,key=lambda j:next_use(j,start));current=initial
 checkpoints=[n for n in range(start,end+1) if origin_scope[:len(ctx[n])]==ctx[n]]
 assert checkpoints[0]==start and checkpoints[-1]==end
 moves=[];locations=[(start,current)]
 for c,d in zip(checkpoints,checkpoints[1:]):
  if d==c+1 and ops[d-1][0]=='SWAP' and current in ops[d-1][1] and ' if ' not in ls[d-1]:
   current=next(j for j in ops[d-1][1] if j!=current);locations.append((d,current));continue
  if next_use(current,c)>d:continue
  live=live_at(c)
  assert not(live>>current&1)
  choices=[j for j in range(62) if j!=current and not(live>>j&1) and next_use(j,c)>d]
  if not choices:return None
  other=max(choices,key=lambda j:next_use(j,c));moves.append(dict(after=c,old=current,new=other))
  current=other;locations.append((c,current))
 phase_slot=initial
 for point,wire in locations:
  if point<phase:phase_slot=wire
 return dict(initial=initial,final=current,phase=phase_slot,moves=moves)
rng=np.random.default_rng(411)
xs=np.unique(np.r_[np.arange(1,1025),[2**k+d for k in range(2,22) for d in (-1,0,1)],rng.integers(1,3133453,a.samples)])
N=len(xs);M=(1<<N)-1
pack=lambda v:int.from_bytes(np.packbits(v.astype(np.uint8),bitorder='little').tobytes(),'little')
q=[pack((xs>>j)&1) if j<22 else 0 for j in range(62)];b={};stack=[M]
recent=[];pending={};records=[];free_records=[];t0=time.time()
costs={r['line']:r['mean'] for r in json.loads((W/a.costs).read_text())['records']}
for n,line in enumerate(ls,1):
 ps=line.split();op,ids,scope=ops[n-1];cond=stack[-1]
 if 'if' in ps:cond&=b.get(int(ps[-1][1:]),0)
 if op=='CCZ':
  if a.quadratic:
   phase_wires=[j for j in range(62) if q[j]&cond]
   phase_labels=[[]]+[[j] for j in phase_wires]+[list(pair) for pair in itertools.combinations(phase_wires,2)]
   phase_values=[]
   for term in phase_labels:
    value=cond
    for j in term:value&=q[j]
    phase_values.append(value)
   phase_gf=GF(phase_values);target=q[ids[0]]&q[ids[1]]&q[ids[2]]&cond
   free_sol=phase_gf.solve(target)
   if free_sol is not None:
    terms=[term for k,term in enumerate(phase_labels) if free_sol>>k&1]
    record=dict(line=n,instruction=line,op='CCZ_QUADRATIC',terms=terms,removed_mean=costs[n])
    free_records.append(record);print('FREE_QUADRATIC_NOMINATION',json.dumps(record),flush=True)
  for old in recent:
   start=old['line'];origin_scope=old['scope']
   if n-start>a.span or scope[:len(origin_scope)]!=origin_scope:continue
   end=n
   while end<len(ls) and ctx[end]!=origin_scope:end+=1
   if end>=len(ls):continue
   route=route_cache(start,end,origin_scope,{old['wire']},n) if a.route else None
   slot=route['phase'] if route else cache_slot(start,end,{old['wire']},old['zero_mask'] if a.branch_slots else None) if not a.route else None
   if slot is None:continue
   active=cond
   if active.bit_count()<128:continue
   if a.quadratic:
    if free_sol is not None:continue
    values=[old['value']&active]+[old['value']&q[j]&active for j in phase_wires]
    labels=[[slot]]+[[slot,j] for j in phase_wires]
    gf=GF();gf.rows=phase_gf.rows.copy();offset=len(phase_labels)
    for k,value in enumerate(values):gf.add(value,1<<(offset+k))
    sol=gf.solve(target)
    if sol is None:continue
    all_labels=phase_labels+labels
    r=dict(origin=start,origin_wire=old['wire'],cache=slot,phase=n,end=end,
     phase_terms=[term for k,term in enumerate(all_labels) if sol>>k&1],removed_mean=costs[n])
    if route:r['route']=route
    pending.setdefault(end,[]).append((r,old['value'],old['guard']))
   else:
    wires=[j for j in range(62) if j!=slot and q[j]&active]
    values=[active]+[q[j]&active for j in wires]+[old['value']&active]
    gf=GF(values)
    for u,v,z in [(ids[0],ids[1],ids[2]),(ids[0],ids[2],ids[1]),(ids[1],ids[2],ids[0])]:
     sol=gf.solve(q[u]&q[v]&active)
     if sol is None or not(sol>>(len(values)-1)&1):continue
     terms=[[]]+[[j] for j in wires]
     used=[term for k,term in enumerate(terms) if sol>>k&1]
     r=dict(origin=start,origin_wire=old['wire'],cache=slot,phase=n,end=end,
      pair=[u,v],third=z,linear_terms=used,removed_mean=costs[n])
     if route:r['route']=route
     pending.setdefault(end,[]).append((r,old['value'],old['guard']))
 if op=='HMR':
  zero_mask=sum(1<<j for j in range(62) if not(q[j]&cond))
  recent.append(dict(line=n,wire=ids[0],scope=scope,value=q[ids[0]],guard=cond,zero_mask=zero_mask))
  recent=[r for r in recent if n-r['line']<=a.span]
 if op=='PUSH_CONDITION':stack.append(cond)
 elif op=='POP_CONDITION':stack.pop()
 elif op=='X':q[ids[0]]^=cond
 elif op=='CX':q[ids[1]]^=q[ids[0]]&cond
 elif op=='CCX':q[ids[2]]^=q[ids[0]]&q[ids[1]]&cond
 elif op in ('SWAP','CSWAP'):
  u,v=ids[-2:];d=(q[u]^q[v])&cond
  if op=='CSWAP':d&=q[ids[0]]
  q[u]^=d;q[v]^=d
 elif op in ('R','HMR'):
  q[ids[0]]&=M^cond
  if op=='HMR':
   bit=int(ps[2][1:]);outcome=int.from_bytes(rng.bytes((N+7)//8),'little')&M
   b[bit]=(b.get(bit,0)&(M^cond))^(outcome&cond)
 elif op.startswith('BIT_'):
  bit=int(ps[1][1:]);old=b.get(bit,0)
  if op=='BIT_INVERT':b[bit]=old^cond
  elif op=='BIT_STORE0':b[bit]=old&(M^cond)
  elif op=='BIT_STORE1':b[bit]=old|cond
 elif op in ('Z','CZ','CCZ','NEG','Z_POW','REGISTER','APPEND_TO_REGISTER','INFO_TAG'):pass
 else:raise ValueError(line)
 for record,value,active in pending.pop(n,[]):
  final_slot=record.get('route',{}).get('final',record['cache'])
  wires=[j for j in range(62) if j!=final_slot and q[j]&active]
  labels=[[]]+[[j] for j in wires]+[list(pair) for pair in itertools.combinations(wires,2)]
  values=[]
  for term in labels:
   v=active
   for j in term:v&=q[j]
   values.append(v)
  sol=GF(values).solve(value&active)
  if sol is None:continue
  record['cleanup_terms']=[term for k,term in enumerate(labels) if sol>>k&1]
  records.append(record);print('CACHE_NOMINATION',json.dumps(record),flush=True)
artifact=dict(evidence='estimate',source=source,trajectories=N,span=a.span,
 records=records,seconds=time.time()-t0)
tag=a.tag+('_routed' if a.route else '')
if a.quadratic:tag+='_quadratic'
if a.branch_slots:tag+='_branch'
(W/f'out/analysis/{tag}_screen.json').write_text(json.dumps(artifact,indent=2))
(W/f'out/analysis/{tag}_free_screen.json').write_text(json.dumps(dict(evidence='estimate',source=source,records=free_records),indent=2))
print('DONE',len(records),'seconds',time.time()-t0,flush=True)
