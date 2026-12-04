"""Build the prefix-complete V11 Q61 lookup bridge with dynamic zero-wire reuse.

The lookup compiler omits logical q43 and places q61 on physical q43. The q41
HMR is moved to the lookup boundary, and q43 is rebuilt on its newly clean wire.
After later HMRs, q43 migrates into the newly clean target; remaining clean wires
are allocated lazily to source logical registers. The full exact BDD checker is
required after generation.
"""
from pathlib import Path
import sys,json,re,hashlib,bisect,contextlib,io
import kickmix as km
W=Path('/home/user/work');sys.path.insert(0,str(W/'out/tools'))
SRC=W/'out/analysis/inv_13b5bf7a_q20_retimed/invsqrt.kmx'
PROFILE=W/'out/analysis/inv_13b5bf7a_q20_retimed/liveness_full.json'
BEST=W/'out/modules/v11_lookup61_q43/module.json'
H_INPUTS=W/'bundle/relay_1810/invq_H/candidates/invqh_syed_phase_decode_v2/build_inputs'
OUT=W/'out/candidates/inv_13b5bf7a_q61_simple_lookup_v1';OUT.mkdir(parents=True,exist_ok=True)
source=SRC.read_text().splitlines();best=json.loads(BEST.read_text());summary=best
# Reuse the exact 61-wire V11 lookup module and synthesize recovery for its interface.
lookup=(W/'out/modules/v11_lookup61_q43/lookup.kmx').read_text().splitlines()
recovery=(W/'out/modules/v11_lookup61_q43/simple_recovery.kmx').read_text().splitlines()
# Load the full-input exact support masks from the previously certified V11 source.
prof=json.loads(PROFILE.read_text())['profile'];pn=[int(v[0]) for v in prof];pm=[int(v[1],16) for v in prof]
def live_after(n):
 i=bisect.bisect_right(pn,n)-1
 return pm[i] if i>=0 else 0

def adjusted(n):
 m=live_after(n)
 # q41 is measured at the new boundary and remains absent until the old HMR point.
 if 14363 <= n < 14768:m &= ~(1<<41)
 return m

def q43_alias_mask(mask):
 # During the high-phase eviction, logical q61 rides on the old q43 wire and
 # the source q43 function is absent. The transformed stream calls the carrier q43.
 mask &= ~(1<<43)
 if mask & (1<<61): mask=(mask & ~(1<<61)) | (1<<43)
 return mask
# Parse body after the replaced module, retaining logical-to-physical assignment only for live values.
# The 61-wire lookup output maps q43->p41 and q61->p43; source q41 has already been measured.
start_mask=adjusted(14363)
logical_live=[j for j in range(62) if (start_mask>>j)&1]
assert len(logical_live)==61 and 41 not in logical_live, (len(logical_live),logical_live)
phys={j:j for j in logical_live}
phys.pop(43);phys.pop(61)
phys[43]=41;phys[61]=43
assert len(set(phys.values()))==61 and set(phys.values())==set(range(61)),phys
out=[]
# Keep the prefix byte-for-byte except the q61 reset at line 484. q60 is unused there and is clean.
for i,line in enumerate(source[:523],1):
 if i==484:
  assert line=='R q61',line
  out.append('R q60')
 else:
  out.append(re.sub(r'\bq61\b','q60',line))
out.extend(lookup)
out.append('HMR q41 b12600')
out.extend(recovery)
# Current mapping includes every live source register except q41, whose state was measured.
alloc_log=[];moves=[];peak_map=0
eviction=json.loads((H_INPUTS/'q43_eviction_15588.json').read_text())['relation']
reload=json.loads((H_INPUTS/'q43_reload_16481.json').read_text())
used_bits={int(b) for line in source for b in re.findall(r'\bb(\d+)\b',line)}
used_bits.update(int(b) for line in lookup for b in re.findall(r'\bb(\d+)\b',line))
eviction_bit=max(used_bits)+1
evict_q43_phys=None;evict_q61_phys=None

def replace_qubits(line,ids,mapped):
 new=line
 for qid,pq in zip(ids,mapped):new=re.sub(rf'\bq{qid}\b',f'q{pq}',new)
 return new
def free_physical():
 used=set(phys.values())
 return next((p for p in range(61) if p not in used),None)
def ensure(qid,before_mask,n,role='wire'):
 if qid in phys:return phys[qid]
 if (before_mask>>qid)&1:
  raise RuntimeError(f'line {n}: live logical q{qid} has no physical mapping; map={phys}')
 p=free_physical()
 if p is None:raise RuntimeError(f'line {n}: no zero physical wire for clean logical q{qid}')
 phys[qid]=p;alloc_log.append({'line':n,'logical':qid,'physical':p,'role':role})
 return p
def emit_migration(line,target_q,new):
 if any(v==new for q,v in phys.items() if q!=43):raise RuntimeError(f'migration target physical q{new} still mapped at {line}')
 old=phys[43]
 if old==new:raise RuntimeError(f'q43 already on q{target_q} physical at line {line}')
 out.append(f'SWAP q{old} q{new}')
 phys[43]=new
 # The measured logical target is already absent from the live map.
 moves.append({'after_source_line':line,'new_physical':new,'old_physical':old,'target_logical_removed':target_q})

def support_phys(name, *, during_alias=False):
 qid=int(name[1:])
 if during_alias and qid==61:qid=43
 if qid not in phys:raise RuntimeError(f'relation support {name} has no physical map; during_alias={during_alias}')
 return f'q{phys[qid]}'

def parity_into(target,support,constant=False,during_alias=False):
 if constant:out.append(f'X q{target}')
 for name in support:out.append(f'CX {support_phys(name,during_alias=during_alias)} q{target}')

def uncompute_parity(target,support,constant=False,during_alias=False):
 for name in reversed(support):out.append(f'CX {support_phys(name,during_alias=during_alias)} q{target}')
 if constant:out.append(f'X q{target}')

def add_q43_eviction():
 global evict_q43_phys,evict_q61_phys
 if 43 not in phys or 61 not in phys:raise RuntimeError('q43/q61 missing before high-phase eviction')
 evict_q43_phys=phys[43];evict_q61_phys=phys[61]
 out.append(f'HMR q{evict_q43_phys} b{eviction_bit}')
 if eviction['constant']:out.append(f'NEG if b{eviction_bit}')
 for name in eviction['linear']:out.append(f'Z {support_phys(name)} if b{eviction_bit}')
 for factor in eviction['products']:
  pivot=next(name for name in factor['B'] if name not in factor['A'])
  pp=support_phys(pivot)
  if factor.get('B_const',False):out.append(f'X {pp}')
  for name in factor['B']:
   if name!=pivot:out.append(f'CX {support_phys(name)} {pp}')
  parity_into(evict_q43_phys,factor['A'],factor.get('A_const',False))
  out.append(f'CZ q{evict_q43_phys} {pp} if b{eviction_bit}')
  uncompute_parity(evict_q43_phys,factor['A'],factor.get('A_const',False))
  for name in reversed(factor['B']):
   if name!=pivot:out.append(f'CX {support_phys(name)} {pp}')
  if factor.get('B_const',False):out.append(f'X {pp}')
 # Carry q61 on the evicted q43 physical wire; during the rewritten interval,
 # all source q61 operations are renamed to q43.
 out.append(f'SWAP q{evict_q43_phys} q{evict_q61_phys}')
 phys.pop(43);phys.pop(61);phys[43]=evict_q43_phys

def add_q43_reload():
 global evict_q43_phys,evict_q61_phys
 if evict_q43_phys is None:raise RuntimeError('q43 reload without eviction')
 live=q43_alias_mask(adjusted(16840))
 assert not ((live>>25)&1) and not ((live>>26)&1) and not ((live>>51)&1), 'reload scratch/target not clean'
 free=[p for p in range(61) if p not in set(phys.values())]
 if len(free)<3:raise RuntimeError(f'not enough free reload wires at 16840: {free}')
 scratch_a,scratch_b,target=free[:3]
 if reload['constant']:out.append(f'X q{target}')
 for name in reload['linear']:out.append(f'CX {support_phys(name,during_alias=True)} q{target}')
 for factor in reload['factors']:
  parity_into(scratch_a,factor['A_support'],factor.get('A_const',False),during_alias=True)
  parity_into(scratch_b,factor['B_support'],factor.get('B_const',False),during_alias=True)
  out.append(f'CCX q{scratch_a} q{scratch_b} q{target}')
  uncompute_parity(scratch_b,factor['B_support'],factor.get('B_const',False),during_alias=True)
  uncompute_parity(scratch_a,factor['A_support'],factor.get('A_const',False),during_alias=True)
 # Move the q61 carrier off the temporary q43 alias into the now-clean parity
 # scratch, and keep the rebuilt q43 on its clean target. The logical-to-physical
 # map is restored even when the original q61 slot was reused in the interval.
 carry=phys[43]
 out.append(f'SWAP q{carry} q{scratch_a}')
 phys.pop(43);phys[61]=scratch_a;phys[43]=target
 moves.append({'after_source_line':16840,'kind':'q43_reload','target_physical':target,'scratch_physical':[scratch_a,scratch_b]})

# Source lines after the lookup, with q41's old HMR omitted.
for n,line in enumerate(source[14363:],14364):
 original_line=line
 during_q43_alias=(15965 <= n <= 16840)
 if n==15965:add_q43_eviction()
 if during_q43_alias:
  assert 'q43' not in line.split(), f'unexpected source q43 use in eviction window at {n}: {line}'
  line=re.sub(r'\bq61\b','q43',line)
 p=line.split();op=p[0]
 ids=[int(v[1:]) for v in p if re.fullmatch(r'q\d+',v)]
 if n==14768:
  assert line=='HMR q41 b12600',line
  continue
 before=adjusted(n-1);after=adjusted(n)
 if during_q43_alias:
  before=q43_alias_mask(before);after=q43_alias_mask(after)
 migration_target_phys=None
 # Preserve classical/control-only instructions unchanged.
 if op in ('PUSH_CONDITION','POP_CONDITION','BIT_INVERT','BIT_STORE0','BIT_STORE1','INFO_TAG','REGISTER','APPEND_TO_REGISTER'):
  out.append(line)
 elif op=='X':
  a=ensure(ids[0],before,n,'target');out.append(replace_qubits(line,ids,[a]))
 elif op=='CX':
  a,b=ids
  if not ((before>>a)&1):pass
  else:
   pa=ensure(a,before,n,'control');pb=ensure(b,before,n,'target');out.append(replace_qubits(line,ids,[pa,pb]))
 elif op=='CCX':
  a,b,t=ids
  if not ((before>>a)&1 and (before>>b)&1):pass
  elif not ((after>>t)&1) and not ((before>>t)&1):pass
  else:
   pa=ensure(a,before,n,'control');pb=ensure(b,before,n,'control');pt=ensure(t,before,n,'target');out.append(replace_qubits(line,ids,[pa,pb,pt]))
 elif op=='SWAP':
  a,b=ids
  if not ((before>>a)&1 or (before>>b)&1):pass
  else:
   pa=ensure(a,before,n,'swap');pb=ensure(b,before,n,'swap');out.append(replace_qubits(line,ids,[pa,pb]))
 elif op=='CSWAP':
  c0,a,b=ids
  if not ((before>>c0)&1):pass
  else:
   pc=ensure(c0,before,n,'control');pa=ensure(a,before,n,'swap');pb=ensure(b,before,n,'swap');out.append(replace_qubits(line,ids,[pc,pa,pb]))
 elif op=='HMR':
  qid=ids[0];pq=ensure(qid,before,n,'measurement');out.append(f'HMR q{pq} {p[2]}')
  if n in (14889,15029,15165):migration_target_phys=pq
 elif op=='R':
  qid=ids[0]
  if (before>>qid)&1:
   pq=ensure(qid,before,n,'reset');out.append(f'R q{pq}')
 elif op in ('Z','CZ','CCZ','NEG','Z_POW'):
  if op=='NEG':out.append(line)
  elif op=='Z_POW':
   qid=ids[0]
   if (before>>qid)&1:
    pq=ensure(qid,before,n,'phase');out.append(re.sub(r'\bq\d+\b',f'q{pq}',line,count=1))
  elif all((before>>qid)&1 for qid in ids):
   mapped=[ensure(qid,before,n,'phase') for qid in ids]
   new=line
   for qid,pq in zip(ids,mapped):new=re.sub(rf'\bq{qid}\b',f'q{pq}',new)
   out.append(new)
 else:
  # Copy non-qubit op lines; any qubit-bearing opcode must be handled explicitly above.
  if ids:raise RuntimeError(f'line {n}: unsupported qubit opcode {line}')
  out.append(line)
 # Apply source liveness after this operation. Any dead source value leaves a zero physical wire.
 for qid in list(phys):
  if not ((after>>qid)&1):phys.pop(qid)
 # The first measured targets create a clean destination for the still-live q43 carrier.
 if n in (14889,15029,15165):
  target_q={14889:40,15029:35,15165:34}[n]
  if migration_target_phys is None:raise RuntimeError(f'no measured target physical at {n}')
  emit_migration(n,target_q,migration_target_phys)
 # Check one-to-one placement for the currently live logical source values.
 current=[q for q in range(62) if (after>>q)&1]
 missing=[q for q in current if q not in phys]
 if missing:
  raise RuntimeError(f'line {n}: live source values unmapped after operation: {missing}')
 if len(set(phys.values()))!=len(phys):raise RuntimeError(f'line {n}: mapping collision')
 peak_map=max(peak_map,len(phys))
 if n==16840:
  add_q43_reload()
  full_mask=adjusted(16840)
  missing=[q for q in range(62) if ((full_mask>>q)&1) and q not in phys]
  if missing:raise RuntimeError(f'after q43 reload, live source registers lack mappings: {missing}')
# Preserve the header while making sure the generated netlist has no q61 reference.
kmx='\n'.join(out)+'\n'
if re.search(r'\bq61\b',kmx):raise RuntimeError('candidate still references physical q61')
(OUT/'invsqrt.kmx').write_text(kmx)
circuit=km.Circuit(kmx);circuit.to_file(str(OUT/'invsqrt.kmb'),format='kmb')
meta={'evidence':'estimate before exact certificate/verifier','source_kmb_sha256':'0c023cdd8a1b68b1ae5beae6df90e332cda10f153a4ebc9c0e056614b6286755',
 'source_kmx_sha256':hashlib.sha256(SRC.read_bytes()).hexdigest(),'candidate_kmx_sha256':hashlib.sha256((OUT/'invsqrt.kmx').read_bytes()).hexdigest(),
 'candidate_kmb_sha256':hashlib.sha256((OUT/'invsqrt.kmb').read_bytes()).hexdigest(),'physical_qubits':circuit.num_qubits,
 'lookup_strategy':best['strategy'],'lookup_seed':best['seed'],'lookup_ccx':summary['synthesized_toffolis'],
 'source_lookup_ccx':summary['original_toffolis'],'lookup_recovery_ccx':sum(x.startswith('CCX ') for x in recovery),
 'migration_swaps':moves,'dynamic_allocations':alloc_log,'peak_mapped_live_source_registers':peak_map,
 'source_hmr_q41_line14768':'moved to immediately after module output; simple lookup recovery is exact local basis replay','q20_hmr_retimed_to_free_q57_pinch':True,'exact_check_pending':True}
(OUT/'build_summary.json').write_text(json.dumps(meta,indent=2))
(OUT/'generator.json').write_text(json.dumps({'script':'out/tools/build_13b_q61_simple_bridge.py','compiler':str(W/'out/tools/build_v11_lookup61_q43_line486_impl.py'),'best_search':str(BEST)},indent=2))
print(json.dumps(meta,indent=2))
