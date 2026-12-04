#!/usr/bin/env python3
"""Search sparse quadratic replacements for uniform-guard CCX target runs."""
from pathlib import Path
import argparse,gc,hashlib,json,sys,time
import numpy as np
ROOT=Path('/home/user/work');sys.path.insert(0,str(ROOT/'bundle/sol_decomp/tools'))
from bdd_boolean import BDD
P=argparse.ArgumentParser();P.add_argument('--inputs',type=int,default=1024);P.add_argument('--random-seed',type=int,default=1133);P.add_argument('--node-limit',type=int,default=1200000);P.add_argument('--signature-assignments',type=int,default=64);P.add_argument('--min-savings',type=float,default=0.05);P.add_argument('--max-line',type=int,default=53841);P.add_argument('--out',default='inv1c5_ccx_target_runs_guard_sparse_random1024_k64.json');A=P.parse_args();T=time.time();sys.setrecursionlimit(10000)
xs=(np.arange(1,A.inputs+1,dtype=np.uint64) if A.random_seed<0 else np.sort(np.random.default_rng(A.random_seed).choice(np.arange(1,3133453,dtype=np.uint64),size=A.inputs,replace=False)));N=len(xs);M=(1<<N)-1;bdd=BDD(1,A.node_limit,0)
class Basis:
 def __init__(self):self.rows={};self.values=[];self.cache={}
 def decompose(self,v):
  if v in self.cache:return self.cache[v]
  orig=v;mask=0
  while v:
   p=v.bit_length()-1;r=self.rows.get(p)
   if r is None:
    i=len(self.values);self.values.append(v);self.rows[p]=(v,i);mask^=1<<i;break
   z,i=r;v^=z;mask^=1<<i
  self.cache[orig]=mask
  if len(self.cache)>50000:self.cache.clear()
  return mask
basis=Basis();support_cache={};bdd_peak=1;globally_dead=[]
def pack(x):return int.from_bytes(np.packbits(np.asarray(x,dtype=np.uint8),bitorder='little').tobytes(),'little')
def merge(*ps):
 o={}
 for p in ps:
  for g,v in p.items():
   z=o.get(g,0)^v
   if z:o[g]=z
   elif g in o:del o[g]
 return o
def weighted(p,g):
 if not g:return {}
 o={}
 for h,v in p.items():
  z=bdd.AND(h,g)
  if z:
   w=o.get(z,0)^v
   if w:o[z]=w
   elif z in o:del o[z]
 return o
def normalize(p):
 by={}
 for g,v in p.items():
  z=bdd.xor(by.get(v,0),g)
  if z:by[v]=z
  elif v in by:del by[v]
 out={}
 for v,g in by.items():
  z=out.get(g,0)^v
  if z:out[g]=z
  elif g in out:del out[g]
 return out
def canonical(p):
 ten={}
 for g,v in p.items():
  m=basis.decompose(v)
  while m:
   bit=m&-m;i=bit.bit_length()-1;m^=bit;z=bdd.xor(ten.get(i,0),g)
   if z:ten[i]=z
   elif i in ten:del ten[i]
 out={}
 for i,g in ten.items():
  z=out.get(g,0)^basis.values[i]
  if z:out[g]=z
  elif g in out:del out[g]
 return out
def product(x,y):
 if not x or not y:return {}
 if x==y:return x.copy()
 o={}
 for g,v in x.items():
  for h,w in y.items():
   z=v&w
   if not z:continue
   c=bdd.AND(g,h)
   if c:
    t=o.get(c,0)^z
    if t:o[c]=t
    elif c in o:del o[c]
 if len(o)>32:o=normalize(o)
 return o
def support(edge):
 if edge in support_cache:return support_cache[edge]
 node=edge>>1
 if bdd.isterm(edge):out=frozenset()
 else:out=frozenset({bdd.var[node]}|set(support(bdd.lo[node]))|set(support(bdd.hi[node])))
 support_cache[edge]=out
 return out
def model_count(edge,nvars):
 memo={}
 def rec(e,level):
  key=(e,level)
  if key in memo:return memo[key]
  if bdd.isterm(e):
   value=bdd.value(e)
   out=(1<<(nvars-level)) if value==1 else 0
  else:
   node=e>>1;c=e&1;v=bdd.var[node]
   lo=bdd.lo[node]^c;hi=bdd.hi[node]^c
   out=(1<<(v-level))*(rec(lo,v+1)+rec(hi,v+1))
  memo[key]=out;return out
 return rec(edge,0)
def eval_guard(edge,assignment):
 while not bdd.isterm(edge):
  node=edge>>1;compl=edge&1
  edge=(bdd.hi[node] if assignment[bdd.var[node]] else bdd.lo[node])^compl
 return bdd.value(edge)
def sat_count(edge,level,nvars,memo):
 key=(edge,level)
 if key in memo:return memo[key]
 if bdd.isterm(edge):
  out=(1<<(nvars-level)) if bdd.value(edge) else 0
 else:
  node=edge>>1;compl=edge&1;v=bdd.var[node]
  lo=bdd.lo[node]^compl;hi=bdd.hi[node]^compl
  out=(1<<(v-level))*(sat_count(lo,v+1,nvars,memo)+sat_count(hi,v+1,nvars,memo))
 memo[key]=out;return out
def sample_satisfying(edge,nvars,rng):
 assignment=rng.integers(0,2,size=nvars,dtype=np.uint8).tolist();memo={}
 def descend(e):
  if bdd.isterm(e):return
  node=e>>1;compl=e&1;v=bdd.var[node]
  lo=bdd.lo[node]^compl;hi=bdd.hi[node]^compl
  c0=sat_count(lo,v+1,nvars,memo);c1=sat_count(hi,v+1,nvars,memo);total=c0+c1
  if total<=0:raise AssertionError('sampling an unsatisfiable BDD branch')
  size=(total.bit_length()+7)//8
  while True:
   draw=int.from_bytes(rng.bytes(size),'little')
   if draw<total:break
  choice=0 if draw<c0 else 1
  assignment[v]=choice;descend(hi if choice else lo)
 descend(edge);return assignment
def eval_poly(poly,guard_values):
 out=0
 for guard,truth in poly.items():
  if guard_values[guard]:out^=truth
 return out&M
def solve_span(features,target):
 rows={}
 for k,(_,value) in enumerate(features):
  v=value;combo=1<<k
  while v:
   pivot=v.bit_length()-1
   row=rows.get(pivot)
   if row is None:
    rows[pivot]=(v,combo);break
   v^=row[0];combo^=row[1]
 out=0;v=target
 while v:
  pivot=v.bit_length()-1
  row=rows.get(pivot)
  if row is None:return None,len(rows)
  v^=row[0];out^=row[1]
 return out,len(rows)
def make_rows(features):
 rows={}
 for _,value in features:
  v=value
  while v:
   pivot=v.bit_length()-1;row=rows.get(pivot)
   if row is None:rows[pivot]=v;break
   v^=row
 return rows
def reduce_rows(v,rows):
 while v:
  pivot=v.bit_length()-1;row=rows.get(pivot)
  if row is None:return v
  v^=row
 return 0
def collect():
 global bdd,q,b,stack,support_cache,bdd_peak,pending_runs,run_conditions,run_guard_values
 old=bdd;bdd_peak=max(bdd_peak,len(old.var));new=BDD(1,A.node_limit,0);mp={0:0}
 def move(e):
  no=e>>1;c=e&1
  if no in mp:return mp[no]^c
  r=new.mk(old.var[no],move(old.lo[no]),move(old.hi[no]));mp[no]=r;return r^c
 q=[{move(g):v for g,v in normalize(d).items() if g} for d in q]
 b={k:move(v) for k,v in b.items()};stack=[move(v) for v in stack]
 pending_runs={k:{'original':{move(g):v for g,v in z['original'].items()}} for k,z in pending_runs.items()}
 run_conditions={k:move(v) for k,v in run_conditions.items()}
 run_guard_values={k:{bit:move(v) for bit,v in snap.items()} for k,snap in run_guard_values.items()}
 bdd=new;support_cache={};gc.collect()
SRC=ROOT/'out/analysis/inv_1c5b1ee2.kmx';ls=SRC.read_text().splitlines()
# Find maximal runs where a target's only q-use events are CCX writes to that target.
qops={'X','CX','CCX','CSWAP','SWAP','Z','CZ','CCZ','NEG','Z_POW','R','HMR'}
touches={i:[] for i in range(62)}
for line_no,text_line in enumerate(ls,1):
 pp=text_line.split()
 if pp and pp[0] in qops:
  ids0=[int(v[1:]) for v in pp[1:] if v.startswith('q') and v[1:].isdigit()]
  for qid in set(ids0):touches[qid].append((line_no,pp[0],ids0,text_line))
runs=[]
for target,seq in touches.items():
 cur=[]
 for event in seq:
  if event[1]=='CCX' and len(event[2])>=3 and event[2][-1]==target:cur.append(event)
  else:
   if len(cur)>=2:runs.append((target,cur))
   cur=[]
 if len(cur)>=2:runs.append((target,cur))
run_start={events[0][0]:(target,events) for target,events in runs}
run_end={events[-1][0]:(target,events) for target,events in runs}
run_events_by_line={event[0]:(target,events) for target,events in runs for event in events}
# BDD q-state over sampled x and all independent HMR outcomes.
q=[{1:pack((xs>>j)&1)} if j<22 else {} for j in range(62)];b={};stack=[1];stack_ids=[[]];measurements=[];pending_runs={};run_conditions={};run_guard_ids={};run_guard_values={};run_results=[];ccx_count=ccz_count=cswap_count=0;peak=1
for n,line in enumerate(ls,1):
 if n>A.max_line:break
 p=line.split();op=p[0];cond=stack[-1]
 if 'if' in p:cond=bdd.AND(cond,b.get(int(p[-1][1:]),0))
 ids=[int(v[1:]) for v in p[1:] if v.startswith('q') and v[1:].isdigit()]
 if op=='CCX':
  ccx_count+=1
  if n in run_events_by_line:
   run_conditions[n]=cond;run_guard_ids[n]=stack_ids[-1].copy()
   if 'if' in p:run_guard_ids[n].append(int(p[-1][1:]))
   run_guard_values[n]={bit:b.get(bit,0) for bit in run_guard_ids[n]}
  if n in run_start:
   target,events=run_start[n]
   pending_runs[n]={'target':target,'original':canonical(q[target]),'events':events}
 elif op=='CCZ':ccz_count+=1
 elif op=='CSWAP':cswap_count+=1
 if op=='PUSH_CONDITION':
  stack.append(cond);stack_ids.append(stack_ids[-1]+[int(p[-1][1:])])
 elif op=='POP_CONDITION':stack.pop();stack_ids.pop()
 elif op=='X':q[ids[0]]=merge(q[ids[0]],{cond:M} if cond else {})
 elif op=='CX':q[ids[1]]=merge(q[ids[1]],weighted(q[ids[0]],cond))
 elif op=='CCX':q[ids[2]]=merge(q[ids[2]],weighted(product(q[ids[0]],q[ids[1]]),cond))
 elif op=='CSWAP':
  d=weighted(product(q[ids[0]],merge(q[ids[1]],q[ids[2]])),cond);q[ids[1]]=merge(q[ids[1]],d);q[ids[2]]=merge(q[ids[2]],d)
 elif op=='SWAP':
  d=weighted(merge(q[ids[0]],q[ids[1]]),cond);q[ids[0]]=merge(q[ids[0]],d);q[ids[1]]=merge(q[ids[1]],d)
 elif op=='HMR':
  z=ids[0];bit=int(p[2][1:]);varidx=len(measurements);var=bdd.mk(varidx,0,1);measurements.append((n,bit,z,varidx));old=b.get(bit,0);b[bit]=bdd.ite(cond,var,old);q[z]=merge(q[z],weighted(q[z],cond))
 elif op=='R':pass
 elif op.startswith('BIT_'):
  bit=int(p[1][1:]);old=b.get(bit,0)
  if op=='BIT_INVERT':b[bit]=bdd.xor(old,cond)
  elif op=='BIT_STORE0':b[bit]=bdd.ite(cond,0,old)
  elif op=='BIT_STORE1':b[bit]=bdd.ite(cond,1,old)
 elif op in ('Z','CZ','CCZ','NEG','Z_POW','INFO_TAG','APPEND_TO_REGISTER','REGISTER'):pass
 else:raise ValueError((n,line))
 for j in set(ids):
  if len(q[j])>16:q[j]=canonical(q[j])

 if op in ('X','CX','CCX','SWAP','CSWAP','R','HMR'):
  for j in set(ids):
   if len(q[j])>1:q[j]=canonical(q[j])
 if n in run_end:
  target,events=run_end[n];start_line=events[0][0];state=pending_runs.pop(start_line)
  delta=canonical(merge(state['original'],q[target]))
  run_conds=[run_conditions.pop(event[0]) for event in events]
  run_guard_id_list=[run_guard_ids.pop(event[0]) for event in events]
  guard_snapshots=[run_guard_values.pop(event[0]) for event in events]
  cond_probs=[model_count(c,len(measurements))/(1<<len(measurements)) for c in run_conds]
  result={'target':target,'start_line':start_line,'end_line':n,'gate_lines':[e[0] for e in events],
    'gates':[e[3] for e in events],'run_length':len(events),'mean_ccx_cost':sum(cond_probs)}
  m=len(measurements)
  # Rewriting is direct only when every source CCX in the run has the same
  # semantic guard. Then the run can be replaced in place under that guard.
  if run_conds and run_conds[0] and all(c==run_conds[0] for c in run_conds):
   branch=run_conds[0];guard_ids=run_guard_id_list[0];snapshot=guard_snapshots[0]
   guard_available=all(b.get(bit,0)==snapshot.get(bit,0) for bit in guard_ids)
   probability=model_count(branch,m)/(1<<m)
   if probability>0:
    rng=np.random.default_rng(A.random_seed+start_line*1009+n)
    q_sigs=[0]*62;target_sig=0
    for sample_i in range(A.signature_assignments):
     assignment=sample_satisfying(branch,m,rng)
     guard_values={}
     for poly in q+[delta]:
      for guard in poly:
       if guard not in guard_values:guard_values[guard]=bool(eval_guard(guard,assignment))
     qvals=[eval_poly(poly,guard_values) for poly in q]
     offset=sample_i*N
     for j,value in enumerate(qvals):q_sigs[j]|=value<<offset
     target_sig|=eval_poly(delta,guard_values)<<offset
    full=(1<<(A.signature_assignments*N))-1
    affine=[('GLOBAL',full)]
    affine.extend((f'CX q{j} q{target}',q_sigs[j]) for j in range(62) if j!=target and q_sigs[j])
    affine_rows=make_rows(affine);target_res=reduce_rows(target_sig,affine_rows)
    pair_by_res={};pair_values={};pair_count=0
    for i in range(62):
     if i==target or not q_sigs[i]:continue
     for j in range(i+1,62):
      if j==target or not q_sigs[j]:continue
      pair=q_sigs[i]&q_sigs[j]
      if not pair:continue
      pair_count+=1;res=reduce_rows(pair,affine_rows)
      if res:
       pair_by_res.setdefault(res,(i,j));pair_values[(i,j)]=pair
    chosen=[]
    if not target_res:
     chosen=[]
    elif target_res in pair_by_res:
     chosen=[pair_by_res[target_res]]
    else:
     for res1,pair1 in pair_by_res.items():
      pair2=pair_by_res.get(target_res^res1)
      if pair2 is not None and pair1!=pair2:
       chosen=[pair1,pair2];break
    if len(chosen)<len(events):
     residual_target=target_sig
     selected=[]
     for i,j in chosen:
      residual_target^=pair_values[(i,j)]
      selected.append(f'CCX q{i} q{j} q{target}')
     affine_combo,rank=solve_span(affine,residual_target)
     if affine_combo is not None:
      selected.extend(affine[k][0] for k in range(len(affine)) if affine_combo>>k&1)
      mean_saved=(len(events)-len(chosen))*probability
      if mean_saved>=A.min_savings:
       run_results.append({'target':target,'start_line':start_line,'end_line':n,'gate_lines':[e[0] for e in events],
        'uniform_guard_edge':branch,'branch_guard_bits':guard_ids,'branch_probability':probability,
        'guard_available_at_run_end':guard_available,'guard_snapshot_required':not guard_available,
        'expected_mean_ccx_saving':mean_saved,
        'replacement':{'gates':selected,'ccx_pairs':[list(x) for x in chosen],'ccx_term_count':len(chosen)},
        'span_rank':rank,'affine_feature_count':len(affine),'quadratic_feature_count':pair_count,
        'sample_inputs':N,'sample_assignments':A.signature_assignments,'signature_bits':A.signature_assignments*N})

 if n%5000==0:
  print('PROGRESS',n,'nodes',len(bdd.var),'measurements',len(measurements),'runs',len(runs),'hits',len(run_results),'seconds',round(time.time()-T,1),flush=True)
 if len(bdd.var)>180000:
  print('COLLECT',n,'nodes',len(bdd.var),flush=True);collect()
result={'evidence':'partial-check: exact sampled-x Boolean run delta over all symbolic HMR outcomes; for uniform-guard target-write runs search one- and two-CCX quadratic replacements modulo affine functions of final quantum wires',
 'source_kmb_sha256':hashlib.sha256((ROOT/'bundle/inv_1c5b1ee2/invsqrt.kmb').read_bytes()).hexdigest(),
 'source_kmx_sha256':hashlib.sha256(SRC.read_bytes()).hexdigest(),'sample_inputs':N,'random_seed':A.random_seed,
 'sample_x_sha256':hashlib.sha256(xs.tobytes()).hexdigest(),'measurements':len(measurements),
 'gate_counts_examined':{'CCX':ccx_count,'CCZ':ccz_count,'CSWAP':cswap_count},'static_run_count':len(runs),
 'run_length_histogram':{str(k):sum(1 for _,e in runs if len(e)==k) for k in sorted({len(e) for _,e in runs})},
 'hits':run_results,'bdd_peak_nodes':bdd_peak,'seconds':time.time()-T}
out=ROOT/'out/analysis'/A.out;out.write_text(json.dumps(result,indent=2)+'\n');print('DONE',json.dumps({'runs':len(runs),'hits':len(run_results),'bdd_peak_nodes':bdd_peak,'seconds':result['seconds']},indent=2),flush=True)
