#!/usr/bin/env python3
"""Lower-memory exact candidate-75 reachable-domain check with CryptoMiniSat simplification disabled."""
import collections,hashlib,json,lzma,mmap,os,sys,tempfile,time
BASE=os.path.dirname(os.path.abspath(__file__))
import pycryptosat

ROOT=os.path.join(BASE,'dqi_sections_cd71')
REACH=os.path.join(BASE,'initial_prefix_reachability.json');SCREEN=os.path.join(BASE,'target_info.json')
OUT=os.path.join(BASE,'out','dirty_q_candidate75_valid_lowmemory.json')
os.makedirs(os.path.dirname(OUT),exist_ok=True)
START=2698119;CUT=6070338;QCOUNT=892
def parse(raw):
 t=raw.decode().strip().split() if isinstance(raw,bytes) else raw.split()
 if not t:return '',[],None
 op=t[0]
 if 'if' in t:j=t.index('if');args=t[1:j];cond=t[j+1]
 else:args=t[1:];cond=None
 return op,args,cond
def qid(s):return int(s[1:]) if s and s[0]=='q' and s[1:].isdigit() else None
def sym_form(mask,const):return (mask<<1)|int(bool(const))

target_info=json.load(open(SCREEN))
reach_meta=json.load(open(REACH))
if target_info['target_sha256']!='cd71c4822aa090ad859a826acd0d289e699f631d4c55f6337036cccce90fa671':
 raise RuntimeError('target SHA mismatch')
for name in ('prefix','extract'):
 actual=hashlib.sha256(open(os.path.join(ROOT,name+'.kmx.xz'),'rb').read()).hexdigest()
 if actual!=target_info['source_sha256'][name]: raise RuntimeError(f'{name} KMX SHA mismatch')
if reach_meta['compressed_sha256']!=target_info['source_sha256']['prefix']:
 raise RuntimeError('prefix reachability certificate/source mismatch')
t0=time.time();nlines=CUT-START;tmp=tempfile.NamedTemporaryFile(prefix='dirty_xordag127_',suffix='.kmx',dir=BASE,delete=False);path=tmp.name
try:
 with lzma.open(ROOT+'/extract.kmx.xz','rb') as src:
  for i,raw in enumerate(src):
   if i>=nlines:break
   tmp.write(raw)
 tmp.flush();tmp.close()
 # Backward static q-state cone for candidate-75 target and source wires.
 keep=bytearray(nlines);need={849,840};cone=collections.Counter()
 with open(path,'rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
  pos=len(data);idx=nlines-1
  while pos>0:
   st=data.rfind(b'\n',0,pos-1)+1;raw=data[st:pos].rstrip(b'\n');pos=st;op,args,cond=parse(raw)
   if not op:idx-=1;continue
   qs=[qid(a) for a in args]
   if cond and op in ('X','CX','CCX','R','HMR','SWAP','CSWAP'):raise RuntimeError(f'conditional q-state gate at {START+idx}')
   live=False
   if op=='X':live=qs[0] in need
   elif op=='CX':
    a,t=qs;live=t in need
    if live:need.add(a)
   elif op=='CCX':
    a,b,t=qs;live=t in need
    if live:need.update((a,b))
   elif op in ('R','HMR'):
    t=qs[0];live=t in need
    if live:need.discard(t)
   elif op=='SWAP':
    a,b=qs;live=a in need or b in need
    if live:need.update((a,b))
   elif op=='CSWAP':
    c,a,b=qs;live=a in need or b in need
    if live:need.update((c,a,b))
   if live:keep[idx]=1;cone[op]+=1
   idx-=1
  if idx!=-1:raise RuntimeError('backward slice line mismatch')
 print('cone_ready',sum(cone.values()),flush=True)
 # Exact packed XOR/AND circuit from the verified valid extract-entry image.
 reach=json.load(open(REACH));q=[0]*QCOUNT
 for r in reach['section_entry_affine_rows']:q[r['q_wire']]=sym_form(int(r['input_mask_hex'],16),r['constant'])
 next_atom=841;and_cache={};and_parents={};and_nodes=0;forward=collections.Counter()
 def product(a,b):
  global next_atom,and_nodes
  if a==0 or b==0:return 0
  if a==1:return b
  if b==1:return a
  if a==b:return a
  if (a^b)==1:return 0
  k=(a,b) if a<b else (b,a)
  if k in and_cache:return 1<<and_cache[k]
  z=next_atom;next_atom+=1;and_nodes+=1;and_cache[k]=z;and_parents[z]=k
  return 1<<z
 seen=0
 with lzma.open(ROOT+'/extract.kmx.xz','rb') as src:
  for idx,raw in enumerate(src):
   if idx>=nlines:break
   if not keep[idx]:continue
   op,args,cond=parse(raw);qs=[qid(a) for a in args]
   if op=='X':q[qs[0]]^=1
   elif op=='CX':a,t=qs;q[t]^=q[a]
   elif op=='CCX':a,b,t=qs;q[t]^=product(q[a],q[b])
   elif op in ('R','HMR'):q[qs[0]]=0
   elif op=='SWAP':a,b=qs;q[a],q[b]=q[b],q[a]
   elif op=='CSWAP':
    c,a,b=qs;q[b]^=q[a];q[a]^=product(q[c],q[b]);q[b]^=q[a]
   else:raise RuntimeError(f'unexpected retained {op} at {START+idx}')
   seen+=1;forward[op]+=1
 if seen!=sum(cone.values()):raise RuntimeError('cone/replay mismatch')
 print('symbolic_ready',and_nodes,flush=True)
 D=q[849]^q[840]
 # Only AND atoms reachable from A or B need constraints.
 roots=set()
 for form in (D,):
  m=form>>841
  while m:lsb=m&-m;roots.add(lsb.bit_length()+840);m^=lsb
 ancestors=set();todo=list(roots)
 while todo:
  z=todo.pop()
  if z in ancestors:continue
  ancestors.add(z)
  for form in and_parents[z]:
   m=form>>841
   while m:
    lsb=m&-m;parent=lsb.bit_length()+840;m^=lsb
    if parent not in ancestors:todo.append(parent)
 print('ancestry_ready',len(ancestors),flush=True)
 # Build a GF(2) basis over all unique control/factor forms.  Dependent forms
 # then need only a short XOR of basis variables, reducing long native rows.
 forms={D&~1}
 for z in ancestors:
  for form in and_parents[z]:forms.add(form&~1)
 basis_pivot={};basis_rows=[]
 for form in sorted(forms,key=lambda x:(x.bit_count(),x)):
  v=form
  while v:
   p=v.bit_length()-1
   if p in basis_pivot:
    row,bid=basis_pivot[p];v^=row
   else:
    bid=len(basis_rows);basis_rows.append(v);basis_pivot[p]=(v,bid);break
 def reduce_form(form):
  v=form;coord=0
  while v:
   p=v.bit_length()-1
   if p not in basis_pivot:raise RuntimeError('form outside generated GF2 span')
   row,bid=basis_pivot[p];v^=row;coord^=1<<bid
  return coord
 forms_count=len(forms);coord_sizes=collections.Counter();coord_sum=coord_max=0;coord_cache={}
 for form in forms:
  c=reduce_form(form);weight=c.bit_count();coord_sizes[weight]+=1;coord_sum+=weight;coord_max=max(coord_max,weight)
  if weight<=32:coord_cache[form]=c
 forms.clear();del forms
 print('basis_ready',len(basis_rows),'forms',forms_count,'coord_lits',coord_sum,flush=True)
 row_weight_sum=sum(x.bit_count() for x in basis_rows)
 print('basis_row_weight_sum',row_weight_sum,'basis_row_weight_max',max(x.bit_count() for x in basis_rows),flush=True)
 if os.environ.get('DQI_SAT_DIAG_ONLY')=='1':sys.exit(0)
 def coordinate(form):
  if form in coord_cache:return coord_cache[form]
  c=reduce_form(form)
  if c.bit_count()<=32:coord_cache[form]=c
  return c
 threads=int(os.environ.get('VQCC_CPUS','1'));print('solver_threads',threads,flush=True);max_atom=next_atom-1;solver=pycryptosat.Solver(threads=threads,options={'schedsimp':'0','presimp':'0','occsimp':'0','bva':'0','varelim':'0','distill':'0','sweep':'0','congruence':'0','scc':'0','intree':'0','sls':'0','maxnummatrices':'0','autodisablegauss':'1'});next_sat=max_atom+2;parity_cache={};xor_pair_cache={};xor_node_count=0;basis_vars=[]
 def fresh():
  global next_sat
  v=next_sat;next_sat+=1
  return v
 def xor_pair(a,b):
  global xor_node_count
  if a==b:return 0
  key=(a,b) if a<b else (b,a)
  if key in xor_pair_cache:return xor_pair_cache[key]
  z=fresh()
  solver.add_clause([-a,-b,-z]);solver.add_clause([-a,b,z]);solver.add_clause([a,-b,z]);solver.add_clause([a,b,-z])
  xor_pair_cache[key]=z;xor_node_count+=1
  return z
 for row in basis_rows:
  if row&(row-1)==0:
   basis_vars.append(row.bit_length())
  else:
   v=fresh();lits=[v];m=row
   while m:lsb=m&-m;lits.append(lsb.bit_length());m^=lsb
   solver.add_xor_clause(lits,False);basis_vars.append(v)
 print('basis_encoded',len(basis_vars),flush=True)
 def parity_var(terms):
  global xor_node_count
  if not terms:return 0
  if terms in parity_cache:return parity_cache[terms]
  if terms&(terms-1)==0:
   v=basis_vars[terms.bit_length()-1];parity_cache[terms]=v;return v
  n=terms.bit_count();want=n//2;lo=0;hi=terms.bit_length()-1
  while lo<hi:
   mid=(lo+hi)//2
   if (terms&((1<<(mid+1))-1)).bit_count()<want:lo=mid+1
   else:hi=mid
  split=lo+1;low=terms&((1<<split)-1);high=terms^low
  if not low or not high:raise RuntimeError(f'unbalanced parity split for {terms.bit_count()} terms')
  a=parity_var(low);b=parity_var(high);z=xor_pair(a,b);parity_cache[terms]=z
  return z
 def lit_for(form):
  const=form&1;terms=coordinate(form&~1)
  if not terms:return bool(const)
  v=parity_var(terms)
  return -v if const else v
 def add_and(z,a,b):
  la=lit_for(a);lb=lit_for(b)
  if isinstance(la,bool) or isinstance(lb,bool):raise RuntimeError('constant control escaped AND simplification')
  if la==lb:
   # This should have been simplified in the symbolic pass.
   raise RuntimeError('duplicate AND controls escaped symbolic simplification')
  if la==-lb:raise RuntimeError('complementary controls escaped symbolic simplification')
  if z>max_atom:raise RuntimeError(f'AND output {z} exceeds symbolic atom range')
  outvar=z+1
  solver.add_clause([-la,-lb,outvar]);solver.add_clause([la,-outvar]);solver.add_clause([lb,-outvar])
 for z in sorted(ancestors):
  a,b=and_parents[z];add_and(z,a,b)
 print('and_encoded',len(ancestors),'xor_nodes',xor_node_count,flush=True)
 def require_true(form):
  const=form&1;terms=coordinate(form&~1);rhs=1^const
  if not terms:
   if rhs:solver.add_clause([])
   return
  v=parity_var(terms);solver.add_clause([v if rhs else -v])
 require_true(D)
 xor_pair_cache_entries=len(xor_pair_cache);parity_cache_entries=len(parity_cache)
 basis_rank=len(basis_rows);coord_histogram=dict(coord_sizes);factor_ancestor_count=len(ancestors)
 del xor_pair_cache,parity_cache,basis_vars,basis_rows,basis_pivot,coord_cache,coord_sizes
 del and_parents,ancestors,and_cache,q,reach,forward,D
 del coordinate,reduce_form,parity_var,lit_for,add_and,require_true,fresh,xor_pair
 del keep,need,qs
 import gc;gc.collect()
 print('encoded_state_released',flush=True)
 print('solving',flush=True);sat,model=solver.solve();result='sat' if sat else 'unsat'
 cex=[i for i in range(840) if model is not None and model[i+1]] if sat else None
 out={'target_sha256':json.load(open(SCREEN))['target_sha256'],'method':'Exact symbolic replay of the q-state extract cone, with q represented as packed XORs of input and AND atoms. A backward atom-ancestry pass retains nonlinear atoms reaching either factor. All needed linear forms are reduced to a GF(2) basis; basis equations use native XOR constraints and dependent forms use shared balanced XOR trees encoded with four CNF clauses per XOR gate. Each relevant AND atom uses three CNF clauses. The exact prefix affine image seeds q0..q891 from 840 free input variables. SAT asks whether the target parity differs from q849 xor q840; UNSAT proves the candidate parity for every valid input and arbitrary HMR outcome.','candidate_index':75,'first_read_line_full':6070338,'relation':'q849 xor q840','relation_counterexample_query':'q849 xor q840 = 1','cone_q_gate_counts':dict(cone),'cone_q_gate_lines':sum(cone.values()),'symbolic_and_nodes_total':and_nodes,'factor_and_ancestors':factor_ancestor_count,'distinct_control_forms':forms_count,'gf2_form_rank':basis_rank,'basis_row_literal_count':row_weight_sum,'coordinate_weight_histogram':coord_histogram,'coordinate_literal_sum':coord_sum,'coordinate_max_weight':coord_max,'cnf_and_clauses':3*factor_ancestor_count,'shared_cnf_xor_nodes':xor_node_count,'xor_pair_cache_entries':xor_pair_cache_entries,'parity_cache_entries':parity_cache_entries,'hybrid_variables':next_sat-1,'solver_result':result,'counterexample_input_indices':cex,'elapsed_seconds':time.time()-t0,'reachability_sha256':hashlib.sha256(open(REACH,'rb').read()).hexdigest(),'status':'exact_valid_domain_identity' if not sat else 'exact_valid_domain_counterexample'}
 json.dump(out,open(OUT,'w'),indent=2);print(json.dumps(out,indent=2))
finally:
 try:tmp.close()
 except Exception:pass
 try:os.unlink(path)
 except Exception:pass
