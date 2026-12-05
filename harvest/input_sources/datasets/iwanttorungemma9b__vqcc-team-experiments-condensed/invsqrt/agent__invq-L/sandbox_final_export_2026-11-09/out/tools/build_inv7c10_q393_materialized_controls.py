#!/usr/bin/env python3
"""Materialize q25/q51 in two zero slots for the exact b393 source window."""
from pathlib import Path
import contextlib,hashlib,io,json,re,runpy
import kickmix as km
ROOT=Path('/home/user/work')
with contextlib.redirect_stdout(io.StringIO()):s=runpy.run_path(str(ROOT/'out/tools/screen_inv7c10_post16006_decoders.py'),run_name='mat_screen')
out=s['out'];src=s['src_before393'];source=(ROOT/'out/analysis/inv_7c10edba.kmx').read_text().splitlines()
prior=(ROOT/'out/analysis/modules/inv7c10_q40_q57_q41_windows.kmx').read_text().splitlines()
probe=json.loads((ROOT/'out/analysis/inv7c10_native_stale_rebased_open_prefix_probe.json').read_text())
handoff=json.loads((ROOT/'out/analysis/modules/inv7c10_virtual_q25_handoff.json').read_text())
physical={int(k):int(v,16) for k,v in probe['actual_physical_output_functions'].items()}
virtual={int(k):int(v,16) for k,v in probe['actual_virtual_output_functions'].items()}
compact={int(k):int(v) for k,v in handoff['input_logical_to_physical'].items()}
ALL=s['ALL'];M=(1<<256)-1;ROWS=8192
def expand(v):
 z=0
 for f in range(32):z|=v<<(256*f)
 return z
flags={}
for i,q in enumerate([0,1,2,3,23]):
 z=0
 for f in range(32):
  if f>>i&1:z|=M<<(256*f)
 flags[q]=z
def apply(q,line,hmr=None):
 p=line.split();op=p[0];ids=[int(x[1:]) for x in p[1:] if x.startswith('q') and x[1:].isdigit()]
 if op=='X':q[ids[0]]^=ALL
 elif op=='CX':q[ids[1]]^=q[ids[0]]
 elif op=='CCX':q[ids[2]]^=q[ids[0]]&q[ids[1]]
 elif op=='SWAP':q[ids[0]],q[ids[1]]=q[ids[1]],q[ids[0]]
 elif op=='CSWAP':
  c,a,b=ids;d=q[c]&(q[a]^q[b]);q[a]^=d;q[b]^=d
 elif op=='HMR':
  if hmr is not None:hmr[p[2]]=q[ids[0]]
  q[ids[0]]=0
 elif op in ('Z','CZ','Z_POW','NEG','R'):pass
 else:raise AssertionError(p)

source_q=[0]*62
for q,v in {**physical,**virtual}.items():source_q[q]=expand(v)
for q,v in flags.items():source_q[q]=v
source_hmr={}
for ln in range(15654,16007):apply(source_q,source[ln-1],source_hmr)
source_b392=source_q.copy();expected=source_q.copy();expected_hmr={}
for ln in range(16007,16016):apply(expected,source[ln-1],expected_hmr)

def addr_only(v):return v==sum((v&M)<<(256*f) for f in range(32))
addr_slots=[i for i,v in enumerate(out) if addr_only(v) and i not in (12,39)]
assert len(addr_slots)==43
with contextlib.redirect_stdout(io.StringIO()):m=runpy.run_path(str(ROOT/'out/tools/price_inv7c10_next_virtual_controls.py'),run_name='fitters')
fit=m['fit'];fit.__globals__['base']=[(i,out[i]&M) for i in addr_slots]
f25=fit(src[25]&M,exclude=39);f51=fit(src[51]&M,exclude=39)
assert f25['ccx_if_materialized']==8 and f51['ccx_if_materialized']==8
q25slot,q51slot=43,44
assert out[q25slot]==out[q51slot]==0

def parity(slots):
 z=0
 for i in slots:z^=out[i]&M
 return z
def solve(columns,target):
 rows={}
 for j,v in enumerate(columns):
  mask=1<<j
  while v:
   p=v.bit_length()-1
   if p not in rows:rows[p]=(v,mask);break
   a,b=rows[p];v^=a;mask^=b
 msk=0;v=target
 while v:
  p=v.bit_length()-1
  if p not in rows:return None
  a,b=rows[p];v^=a;msk^=b
 return msk
def and_gates(a,b,target):
 vals=[out[i]&M for i in addr_slots];gm=[M]+vals
 am=solve(gm,a);bm=solve(gm,b);assert am is not None and bm is not None
 aa=am>>1;pa=next(i for i in range(len(addr_slots)) if aa>>i&1)
 pre=[('CX',addr_slots[j],addr_slots[pa]) for j in range(len(addr_slots)) if j!=pa and aa>>j&1]
 bb=bm>>1
 if bb>>pa&1:bb^=aa^(1<<pa)
 pb=next(i for i in range(len(addr_slots)) if i!=pa and bb>>i&1)
 pre += [('CX',addr_slots[j],addr_slots[pb]) for j in range(len(addr_slots)) if j!=pb and bb>>j&1]
 temp=vals.copy();lines=[]
 for _,c,t in pre:lines.append(f'CX q{c} q{t}');temp[addr_slots.index(t)]^=temp[addr_slots.index(c)]
 flips=[]
 for i,w in ((pa,a),(pb,b)):
  if temp[i]!=w:
   assert temp[i]==(w^M);lines.append(f'X q{addr_slots[i]}');temp[i]^=M;flips.append(addr_slots[i])
 lines.append(f'CCX q{addr_slots[pa]} q{addr_slots[pb]} q{target}')
 for i in reversed(flips):lines.append(f'X q{i}')
 for _,c,t in reversed(pre):lines.append(f'CX q{c} q{t}')
 return lines
def decoder(target,record):
 z=[]
 for p in record['factor_parity_wires']:z+=and_gates(parity(p['a']),parity(p['b']),target)
 if record['affine_correction_constant']:z.append(f'X q{target}')
 z += [f'CX q{i} q{target}' for i in record['affine_correction_wires']]
 return z

append=decoder(q25slot,f25)+decoder(q51slot,f51)
def map_q(m):
 q=int(m.group(1))
 if q==25:return f'q{q25slot}'
 if q==51:return f'q{q51slot}'
 if q==57:return f'q{compact[54]}'
 return f'q{compact[q]}'
append += [re.sub(r'q(\d+)',map_q,source[ln-1]) for ln in range(16007,16016)]
module=prior+append;outdir=ROOT/'out/analysis/modules';kmx=outdir/'inv7c10_q393_materialized_controls.kmx';kmb=outdir/'inv7c10_q393_materialized_controls.kmb'
circuit=km.Circuit('\n'.join(module));circuit.to_file(str(kmx),format='kmx');circuit.to_file(str(kmb),format='kmb')
assert km.Circuit.from_file(kmb,format='kmb')==circuit
emitted=[0]*54
for q,slot in compact.items():emitted[slot]=flags[q] if q in flags else expand(physical.get(q,0))
emitted_hmr={}
for line in module:apply(emitted,line,emitted_hmr)
assert emitted_hmr['b392']==source_hmr['b392'] and emitted_hmr['b393']==expected_hmr['b393']
assert emitted[q25slot]==expected[25] and emitted[q51slot]==expected[51]
for q in (0,2,3,20,21,23,27,28):assert emitted[compact[q]]==expected[q],q
newccx=sum(x.split()[0]=='CCX' for x in append);oldccx=sum(source[ln-1].split()[0]=='CCX' for ln in range(16007,16016))
counts={}
for x in append:
 op=x.split()[0];counts[op]=counts.get(op,0)+1
result={'evidence':'partial-check: exact 256-address x 32-flag replay, q25/q51 materialization and b393 HMR; KMX/KMB roundtrip',
 'source_lines':[16007,16015],'width':54,'q25_q51_temp_slots':[q25slot,q51slot],
 'zero_temp_slots_at_input':[12,43,44,45,46,47,48,49,50,51,52],
 'decoder_ccx':{'q25':len(f25['factor_parity_wires']),'q51':len(f51['factor_parity_wires'])},
 'emitted_ccx':newccx,'source_ccx':oldccx,'net_extra_ccx':newccx-oldccx,'paired_extra_ccx_through_b393':199+newccx-oldccx,
 'gate_counts':counts,'address_flag_rows_checked':ROWS,'hmr_outputs_compared':['b392','b393'],
 'module_kmx':str(kmx),'module_kmx_sha256':hashlib.sha256(kmx.read_bytes()).hexdigest(),
 'module_kmb':str(kmb),'module_kmb_sha256':hashlib.sha256(kmb.read_bytes()).hexdigest(),'kmb_roundtrip_equal':True,
 'limitation':'Slots 43/44 stand for q25/q51 and no longer hold source q4/q5 zeros. Future q4/q5 consumers need a slot-rebinding schedule; no whole-circuit interface is complete.'}
(outdir/'inv7c10_q393_materialized_controls.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
