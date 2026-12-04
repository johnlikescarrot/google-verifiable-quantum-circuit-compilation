"""Splice the exact 178-T tensor into all 182 matched zero-chart sites.
Every emitted region is independently re-parsed and symbolically certified.
"""
import json,hashlib,time,shutil
from pathlib import Path
from joint182_extract import solve,apply,inverse_columns
LOW=(1<<893)-1
new=[tuple(v)for v in json.load(open('out/work/joint_zero178.json'))['terms']]
old=[tuple(map(int,s.split()))for s in Path('out/work/joint_0.txt').read_text().splitlines()[1:]]
proof=json.load(open('out/work/joint178_site_proofs.json'));sites=proof['sites'];assert len(sites)==182 and all(x['status']=='EXACT_MATCH'and x['effective_T']==178 for x in sites)
folder=Path('out/candidates/joint_zero178_v1');assert not folder.exists();folder.mkdir(parents=True);(folder/'official').mkdir();(folder/'proofs').mkdir();(folder/'tools').mkdir()

def linops(columns):
 n=len(columns);rows=[sum(((v>>i)&1)<<j for j,v in enumerate(columns))for i in range(n)];ops=[]
 for j in range(n):
  k=next(i for i in range(j,n)if rows[i]>>j&1)
  if k!=j:rows[j],rows[k]=rows[k],rows[j];ops.append(('SWAP',j,k))
  for i in range(n):
   if i!=j and rows[i]>>j&1:rows[i]^=rows[j];ops.append(('CX',j,i))
 assert rows==[1<<i for i in range(n)]
 return list(reversed(ops))
def linear_lines(cols,qs):return[f'{op} q{qs[a]} q{qs[b]}\n'for op,a,b in linops(cols)]
def bits(x):
 while x:
  v=x&-x;yield v.bit_length()-1;x^=v

def make(data,r):
 A,B=r['sourceA'],r['sourceB'];lines=linear_lines(r['PA'],A)+linear_lines(r['PB'],B)
 lines +=[f'X q{A[j]}\n'for j in bits(r['constA'])]+[f'X q{B[j]}\n'for j in bits(r['constB'])]
 for ma,mb,w in new:
  av,bv=list(bits(ma)),list(bits(mb));out=list(bits(apply(r['C'],w)));assert out
  a,b,t=A[av[0]],B[bv[0]],out[0]
  for j in av[1:]:lines.append(f'CX q{A[j]} q{a}\n')
  for j in bv[1:]:lines.append(f'CX q{B[j]} q{b}\n')
  for j in out[1:]:lines.append(f'CX q{t} q{j}\n')
  lines.append(f'CCX q{a} q{b} q{t}\n')
  for j in reversed(out[1:]):lines.append(f'CX q{t} q{j}\n')
  for j in reversed(bv[1:]):lines.append(f'CX q{B[j]} q{b}\n')
  for j in reversed(av[1:]):lines.append(f'CX q{A[j]} q{a}\n')
 lines +=[f'X q{B[j]}\n'for j in bits(r['constB'])]+[f'X q{A[j]}\n'for j in bits(r['constA'])]
 lines+=linear_lines(inverse_columns(r['PB']),B)+linear_lines(inverse_columns(r['PA']),A)
 lines +=[s for s in data.splitlines(keepends=True)if not s.startswith('CCX ')]
 return ''.join(lines)

def verify(text,expected,r):
 q=[1<<(i+1)for i in range(892)];cliff=[];k=0
 for s in text.splitlines():
  p=s.split();op=p[0]
  if op=='INFO_TAG':continue
  ix=[int(x[1:])for x in p[1:]]
  if op=='CCX':
   a,b,w=expected[k];assert q[ix[0]]==apply(r['A'],a);assert q[ix[1]]==apply(r['B'],b)
   q[ix[2]]^=1<<(893+k);k+=1
  elif op=='CX':q[ix[1]]^=q[ix[0]];cliff.append((op,ix))
  elif op=='SWAP':q[ix[0]],q[ix[1]]=q[ix[1]],q[ix[0]];cliff.append((op,ix))
  elif op=='X':q[ix[0]]^=1;cliff.append((op,ix))
  else:raise ValueError(s)
 assert k==len(expected);L=[v&LOW for v in q]
 for op,ix in reversed(cliff):
  if op=='CX':q[ix[1]]^=q[ix[0]]
  elif op=='SWAP':q[ix[0]],q[ix[1]]=q[ix[1]],q[ix[0]]
  elif op=='X':q[ix[0]]^=1
 for i,v in enumerate(q):assert v&LOW==1<<(i+1)
 for j,(_,_,w)in enumerate(expected):
  output=sum(((v>>(893+j))&1)<<i for i,v in enumerate(q));assert output==apply(r['C'],w)
 return L

src=Path('/tmp/solc_best.kmx').open('rb');dest=Path('/tmp/solc_joint178.kmx').open('wb');cursor=0;line_cursor=0;receipts=[];t=time.time()
for idx,r in enumerate(sites):
 while cursor<r['offset']:
  chunk=src.read(min(1<<20,r['offset']-cursor));assert chunk;dest.write(chunk);cursor+=len(chunk);line_cursor+=chunk.count(b'\n')
 data=src.read(r['end_offset']-r['offset']);assert hashlib.sha256(data).hexdigest()==r['original_sha256'];cursor=r['end_offset'];original=data.decode();replacement=make(original,r)
 assert verify(original,old,r)==verify(replacement,new,r)
 rec=dict(id=idx,old_start=r['start'],old_end=r['end'],new_start=line_cursor+1,new_end=line_cursor+replacement.count('\n'),old_sha256=r['original_sha256'],new_sha256=hashlib.sha256(replacement.encode()).hexdigest(),old_T=182,new_T=178,exact_local_proof='all input affine frames and every rank-one term certified; global tensor equality on 576 basis pairs')
 receipts.append(rec);dest.write(replacement.encode());line_cursor=rec['new_end']
 if idx%20==0:print(idx,'certified','seconds',time.time()-t,flush=True)
while chunk:=src.read(1<<20):dest.write(chunk);line_cursor+=chunk.count(b'\n')
dest.close();src.close()
manifest=dict(source='bundle/dqi_best/dqi.kmb',source_sha256='e8b717389cb9b7c0bf61751ae0791aee436f5759e7aaf32cce6fa354c43a1290',sites=receipts,delta_T=-728,extra_qubits=0,new_kmx='/tmp/solc_joint178.kmx',new_kmx_lines=line_cursor,proof_status='EXACT_ALL_INPUT_AFFINE_FRAME_AND_BILINEAR_TENSOR_EQUIVALENCE',seconds=time.time()-t)
(folder/'splice_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
for name in ['joint_zero178.json','joint178_site_proofs.json','pair3_exact.json','joint_exports.json']:
 shutil.copy2(Path('out/work')/name,folder/'proofs'/name)
for name in ['joint_zero178.py','pair3_exact.py','match_joint178.py','joint182_extract.py','dual_site_model.py','emit_joint178.py']:
 shutil.copy2(Path('out/research')/name,folder/'tools'/name)
print('DONE',len(receipts),'-728T',time.time()-t,flush=True)
