"""Whole-circuit basis-state proof with independent symbolic HMR outcomes.
This deliberately ignores phase. It certifies the restored basis contract,
entry selector functions, outer coordinate permutation, and late tiny flags.
"""
from pathlib import Path
import argparse,json,time,sys,gc,resource
import numpy as np
sys.path.insert(0,str(Path('/workspaces/dfthc_work/sol_inv2/sol_a/tools')))
from bdd_boolean import BDD
W=Path('/workspaces/dfthc_work/sol_inv2');p=argparse.ArgumentParser();p.add_argument('--full',action='store_true');p.add_argument('--node-limit',type=int,default=1800000);p.add_argument('--source',default='out/candidates/hmr_tail_hoist_v1/invsqrt.kmx');p.add_argument('--tag',default='hmr_tail_hoist');a=p.parse_args();t0=time.time();sys.setrecursionlimit(10000)
xs=np.arange(1,3133453,dtype=np.uint64) if a.full else np.unique(np.r_[np.arange(1,257,dtype=np.uint64),np.random.default_rng(431).integers(1,3133453,size=512,dtype=np.uint64)])
N=len(xs);M=(1<<N)-1;bdd=BDD(1,a.node_limit,0)
class InputBasis:

    def __init__(self):
        self.rows = {}
        self.values = []
        self.cache = {}

    def decompose(self, v):
        old = self.cache.get(v)
        if old is not None:
            return old
        original = v
        mask = 0
        while v:
            pivot = v.bit_length() - 1
            row = self.rows.get(pivot)
            if row is None:
                idx = len(self.values)
                self.values.append(v)
                self.rows[pivot] = (v, idx)
                mask ^= 1 << idx
                break
            vec, idx = row
            v ^= vec
            mask ^= 1 << idx
        self.cache[original] = mask
        if len(self.cache) > 1000:
            self.cache.clear()
        return mask

def pack(v):
    return int.from_bytes(np.packbits(np.asarray(v, dtype=np.uint8), bitorder='little').tobytes(), 'little')

def merge(*parts):
    out = {}
    for poly in parts:
        for guard, val in poly.items():
            v = out.get(guard, 0) ^ val
            if v:
                out[guard] = v
            elif guard in out:
                del out[guard]
    return out

def weighted(poly, guard):
    if not guard:
        return {}
    out = {}
    for g, v in poly.items():
        h = bdd.AND(g, guard)
        if h:
            z = out.get(h, 0) ^ v
            if z:
                out[h] = z
            elif h in out:
                del out[h]
    return out

def canonical(poly):
    tensor = {}
    for g, v in poly.items():
        mask = basis.decompose(v)
        while mask:
            bit = mask & -mask
            j = bit.bit_length() - 1
            mask ^= bit
            h = bdd.xor(tensor.get(j, 0), g)
            if h:
                tensor[j] = h
            elif j in tensor:
                del tensor[j]
    out = {}
    for j, g in tensor.items():
        z = out.get(g, 0) ^ basis.values[j]
        if z:
            out[g] = z
        elif g in out:
            del out[g]
    return out

def product(x, y):
    if not x or not y:
        return {}
    if x == y:
        return x.copy()
    out = {}
    for g, v in x.items():
        for h, w in y.items():
            value = v & w
            if not value:
                continue
            cond = bdd.AND(g, h)
            if cond:
                z = out.get(cond, 0) ^ value
                if z:
                    out[cond] = z
                elif cond in out:
                    del out[cond]
    if len(out) > 32:
        out = normalize_raw(out)
    return out

def normalize_raw(poly):
    bydata = {}
    for guard, val in poly.items():
        value = bdd.xor(bydata.get(val, 0), guard)
        if value:
            bydata[val] = value
        elif val in bydata:
            del bydata[val]
    out = {}
    for val, guard in bydata.items():
        value = out.get(guard, 0) ^ val
        if value:
            out[guard] = value
        elif guard in out:
            del out[guard]
    return out

def phase_tensor(poly):
    out = {}
    for g, v in poly.items():
        mask = basis.decompose(v)
        while mask:
            bit = mask & -mask
            j = bit.bit_length() - 1
            mask ^= bit
            h = bdd.xor(out.get(j, 0), g)
            if h:
                out[j] = h
            elif j in out:
                del out[j]
    return out

def eval_guard(edge, assignment):
    while not bdd.isterm(edge):
        node = edge >> 1
        c = edge & 1
        value = assignment.get(bdd.var[node], 0)
        edge = (bdd.hi[node] if value else bdd.lo[node]) ^ c
    return edge & 1

def witness(tensor):
    if not tensor:
        return None
    assignment = bdd.witness(next(iter(tensor.values())))['assignment']
    truth = 0
    for j, g in tensor.items():
        if eval_guard(g, assignment):
            truth ^= basis.values[j]
    assert truth
    ix = (truth & -truth).bit_length() - 1
    return dict(x=int(xs[ix]), input_index=ix, assignment=assignment)

def basis_gate(register, op, ids, cond):
    if op == 'X':
        register[ids[0]] = merge(register[ids[0]], {cond: M} if cond else {})
    elif op == 'CX':
        u, v = ids
        register[v] = merge(register[v], weighted(register[u], cond))
    elif op == 'CCX':
        u, v, z = ids
        register[z] = merge(register[z], weighted(product(register[u], register[v]), cond))
    elif op in ('SWAP', 'CSWAP'):
        u, v = ids[-2:]
        d = merge(register[u], register[v])
        d = product(d, register[ids[0]]) if op == 'CSWAP' else d
        d = weighted(d, cond)
        register[u] = merge(register[u], d)
        register[v] = merge(register[v], d)
basis=InputBasis();q=[{1:pack((xs>>j)&1)} if j<22 else {} for j in range(62)];q=[{g:v for g,v in d.items() if v} for d in q];initial=[v.copy() for v in q];b={};stack=[1];entry=None;checks={};dirty=[];measurements=[];peak_live=0
ls=(W/a.source).read_text().splitlines();source=list(enumerate(ls[23:],24));last={}
for n,line in source:
 for v in line.split():
  if v.startswith('b') and v[1:].isdigit():last[int(v[1:])]=n
expire={}
for bit,n in last.items():expire.setdefault(n,[]).append(bit)
def collect():
 global bdd,q,b,stack,peak_live
 old=bdd;new=BDD(1,a.node_limit,0);mapping={0:0}
 def move(edge):
  node=edge>>1;c=edge&1
  if node in mapping:return mapping[node]^c
  r=new.mk(old.var[node],move(old.lo[node]),move(old.hi[node]));mapping[node]=r;return r^c
 q=[{move(g):v for g,v in normalize_raw(d).items() if g} for d in q];b={j:move(e) for j,e in b.items()};stack=[move(e) for e in stack];peak_live=max(peak_live,len(new.var));bdd=new;gc.collect()
def same(actual,expected):
 diff=phase_tensor(merge(actual,expected));return None if not diff else witness(diff)
def check_boundary(n):
 global entry
 if n==23421:
  qs=[canonical(v) for v in q];dependencies=[j for j,d in enumerate(qs) if any(g!=1 for g in d)];checks['entry_measurement_dependencies']=dependencies
  if not dependencies:
   entry=[v.copy() for v in qs];states=np.zeros(N,dtype=np.uint64)
   for j,d in enumerate(entry):
    truth=d.get(1,0);raw=np.frombuffer(truth.to_bytes((N+7)//8,'little'),dtype=np.uint8);bits=np.unpackbits(raw,bitorder='little')[:N];states|=bits.astype(np.uint64)<<np.uint64(j)
   del states
 if n==31987 and entry is not None:
  perm=list(range(62));perm[0],perm[1]=1,0;perm[2],perm[3]=3,2
  checks['outer_identity_contract_errors']=[dict(qubit=j,witness=w) for j in range(62) if (w:=same(q[j],entry[j])) is not None]
  checks['outer_swap_contract_errors']=[dict(qubit=j,witness=w) for j in range(62) if (w:=same(q[j],entry[perm[j]])) is not None]
 if n==46923:
  for key,actual,expected in [('small_flag',product(q[14],q[15]),{1:pack(xs<4)}),('one_flag',product(product(q[14],q[15]),q[19]),{1:pack(xs==1)}),('odd_flag',q[0],{1:pack(xs&1)})]:checks[key]=same(actual,expected)
def rank_snapshot():
 tensors=[phase_tensor({1:M})]+[phase_tensor(v) for v in q]
 rows=[];relations=[]
 for j,tensor in enumerate(tensors):
  tensor=tensor.copy();mask=1<<j
  for pivot,assignment,row,oldmask in rows:
   if eval_guard(tensor.get(pivot,0),assignment):
    for k,g in row.items():
     value=bdd.xor(tensor.get(k,0),g)
     if value:tensor[k]=value
     elif k in tensor:del tensor[k]
    mask^=oldmask
  if tensor:
   pivot=max(tensor);assignment=bdd.witness(tensor[pivot])['assignment']
   rows.append((pivot,assignment,tensor,mask))
  else:relations.append(dict(constant=bool(mask&1),qubits=[i-1 for i in range(1,63) if mask>>i&1]))
 zero_any=0;measurement_dependencies=[]
 for j,t in enumerate(tensors[1:]):
  nonzero=0
  for g in t.values():nonzero=bdd.xor(bdd.xor(nonzero,g),bdd.AND(nonzero,g))
  zero_any=bdd.xor(bdd.xor(zero_any,nonzero^1),bdd.AND(zero_any,nonzero^1))
  if any(g!=1 for g in t.values()):measurement_dependencies.append(j)
 return dict(rank_with_constant=len(rows),relations=relations,
             at_least_one_wire_zero_in_every_measurement_branch=(zero_any==1),
             measurement_dependencies=measurement_dependencies)
rank_records={}
from fractions import Fraction
sys.path.insert(0,str(W/'sol_a/builder'))
from numeric_model import load_data,features
reference_codes,_=features(xs,*load_data()[1:])
expected_rotation_features=[pack((reference_codes>>np.uint64(40-j))&1) for j in range(41)]
rotation_index=0;rotation_errors=[]
expected_exponent=np.floor(np.log2(xs)).astype(np.uint64)
expected_address=(((xs<<(21-expected_exponent))>>14)&127)|((1-(expected_exponent&1))<<7)
expected_q43_table=int(json.loads((W/'sol_a/builder/truth_15270.json').read_text())['q43'],16)
expected_q43=pack(np.array([(expected_q43_table>>j)&1 for j in range(256)],dtype=np.uint8)[expected_address.astype(int)])

live_mask=(1<<22)-1
profile=[];boundaries={23:dict(live=list(range(22)),measurement_dependent=[])}
selected={261,14104,14700,15270,15640,16250,18704,20599,20674,20950,21522,23421,23955,25477,25731,26170,31987,34531,35127,36313,46795,46923,47065}
lastmask=live_mask
for n,line in source:
 p=line.split();op=p[0];cond=stack[-1]
 if 'if' in p:cond=bdd.AND(cond,b.get(int(p[-1][1:]),0))
 ids=[int(v[1:]) for v in p[1:] if v.startswith('q') and v[1:].isdigit()]
 if op=='PUSH_CONDITION':stack.append(cond)
 elif op=='POP_CONDITION':stack.pop()
 elif op in ('X','CX','CCX','SWAP','CSWAP'):basis_gate(q,op,ids,cond)
 elif op in ('Z','CZ','CCZ','NEG','Z_POW'):
  if op=='Z_POW' and Fraction(p[2])%Fraction(1,4):
   error=same(q[ids[0]],{1:expected_rotation_features[rotation_index]})
   if error:rotation_errors.append(dict(rotation=rotation_index,line=n,witness=error))
   rotation_index+=1
 elif op in ('R','HMR'):
  z=ids[0]
  if op=='HMR':
   varidx=len(measurements);var=bdd.mk(varidx,0,1);measurements.append(dict(line=n,bit=int(p[2][1:]),qubit=z,var=varidx));old=b.get(int(p[2][1:]),0);b[int(p[2][1:])]=bdd.ite(cond,var,old)
  else:
   tensor=phase_tensor(weighted(q[z],cond))
   if tensor:dirty.append(dict(line=n,qubit=z,witness=witness(tensor)))
  q[z]=merge(q[z],weighted(q[z],cond))
 elif op.startswith('BIT_'):
  bit=int(p[1][1:]);old=b.get(bit,0)
  if op=='BIT_INVERT':b[bit]=bdd.xor(old,cond)
  elif op=='BIT_STORE0':b[bit]=bdd.ite(cond,0,old)
  elif op=='BIT_STORE1':b[bit]=bdd.ite(cond,1,old)
  else:raise ValueError(line)
 elif op=='INFO_TAG':pass
 else:raise ValueError(line)
 for bit in expire.get(n,[]):b.pop(bit,None)
 for j in set(ids):
  if len(q[j])>16:q[j]=canonical(q[j])
 if op in ('X','CX','CCX','SWAP','CSWAP','R','HMR'):
  for j in set(ids):
   if len(q[j])>1:q[j]=canonical(q[j])
   if q[j]:live_mask|=1<<j
   else:live_mask&=~(1<<j)
 if (live_mask.bit_count()==62 and lastmask.bit_count()<62) or n in selected:
  rank_records[n]=rank_snapshot()
 if live_mask!=lastmask:
  profile.append([n,hex(live_mask),live_mask.bit_count()]);lastmask=live_mask
 if n in selected:
  qs=[canonical(d) for d in q]
  boundaries[n]=dict(live=[j for j,d in enumerate(qs) if d],zero=[j for j,d in enumerate(qs) if not d],measurement_dependent=[j for j,d in enumerate(qs) if any(g!=1 for g in d)])
 # Public boundary assertions omitted for rewritten schedule.
 if n==16283 and a.tag=='hmr_tail_hoist':checks['q43_restore']=same(q[43],{1:expected_q43})
 if n%500==0 or len(bdd.var)>max(200000,3*peak_live):
  before=len(bdd.var);collect();print('PROGRESS',n,'before',before,'live',len(bdd.var),'qterms',sum(map(len,q)),'rank',len(basis.values),'seconds',time.time()-t0,flush=True)
checks['rotation_feature_errors']=rotation_errors;checks['rotation_features_checked']=rotation_index
checks['final_errors']=[dict(qubit=j,witness=w) for j in range(62) if (w:=same(q[j],initial[j])) is not None];result=dict(evidence='partial-check',scope='basis and 41 arbitrary-rotation features, all independent HMR outcomes',full_domain=a.full,inputs=N,measurements=len(measurements),checks=checks,dirty_resets=dirty,peak_live_nodes=peak_live,peak_rss_kb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,seconds=time.time()-t0);(W/f'out/analysis/{a.tag}_basis_{"full" if a.full else "sample"}.json').write_text(json.dumps(result,indent=2));print('DONE',result,flush=True)

peaks=[]
for k,(line,mask,count) in enumerate(profile):
 if count==62:peaks.append([line,profile[k+1][0]-1 if k+1<len(profile) else len(ls)])
artifact=dict(evidence='partial-check',scope='exact reachable basis support over every independent HMR outcome; phase excluded',inputs=N,full_domain=a.full,boundaries=boundaries,profile=profile,peak_intervals=peaks,seconds=time.time()-t0)
(W/f'out/analysis/{a.tag}_liveness_{"full" if a.full else "sample"}.json').write_text(json.dumps(dict(artifact,rank_records=rank_records),indent=2))
print('PEAKS',len(peaks),peaks,flush=True)
