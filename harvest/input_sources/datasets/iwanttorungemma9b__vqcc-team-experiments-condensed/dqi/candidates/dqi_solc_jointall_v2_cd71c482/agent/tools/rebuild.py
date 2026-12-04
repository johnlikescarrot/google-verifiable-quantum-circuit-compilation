"""Rebuild the joint arithmetic splice from the hash-pinned team-best KMB.
No network, source-generator import, or optimizer search is needed.
"""
import argparse,hashlib,json,tempfile
from pathlib import Path
import kickmix as km
LOW=(1<<893)-1
def apply(columns,value):
 out=0
 while value:
  bit=value&-value;out^=columns[bit.bit_length()-1];value^=bit
 return out
def inverse_columns(columns):
 n=len(columns);rows=[sum(((c>>i)&1)<<j for j,c in enumerate(columns))|(1<<(n+i))for i in range(n)]
 for j in range(n):
  p=next(i for i in range(j,n)if rows[i]>>j&1);rows[j],rows[p]=rows[p],rows[j]
  for i in range(n):
   if i!=j and rows[i]>>j&1:rows[i]^=rows[j]
 return[sum(((rows[i]>>(n+j))&1)<<i for i in range(n))for j in range(n)]

HERE=Path(__file__).resolve().parent.parent
olds=json.loads((HERE/'proofs/old_tensors.json').read_text())
news=json.loads((HERE/'proofs/new_tensors.json').read_text())
sites=json.loads((HERE/'proofs/site_proofs.json').read_text())
def validate_tensors():
 for c,old in olds.items():
  new=news[c]
  for i in range(24):
   for j in range(24):
    values=[]
    for terms in (old,new):
     w=0
     for a,b,v in terms:
      if (a>>i)&(b>>j)&1:w^=v
     values.append(w)
    assert values[0]==values[1],(c,i,j)
 return 576*len(olds)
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

def make(data,r,new):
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


def main():
 import time
 parser=argparse.ArgumentParser()
 parser.add_argument('--base',type=Path,required=True)
 parser.add_argument('--out',type=Path,required=True)
 parser.add_argument('--work',type=Path,required=True)
 parser.add_argument('--base-kmx',type=Path)
 args=parser.parse_args()
 validate_tensors()
 assert not args.out.exists() and not args.work.exists()
 args.work.mkdir(parents=True)
 start=time.time()
 source_hash=hashlib.file_digest(args.base.open('rb'),'sha256').hexdigest()
 assert source_hash=='e8b717389cb9b7c0bf61751ae0791aee436f5759e7aaf32cce6fa354c43a1290'
 base=args.base_kmx or args.work/'base.kmx'
 patched=args.work/'patched.kmx'
 if args.base_kmx is None:
  c=km.Circuit.from_file(args.base);c.to_file(base,format='kmx');del c
 cursor=0;line_cursor=0;receipts=[]
 with base.open('rb') as src,patched.open('wb') as dest:
  for index,r in enumerate(sites):
   while cursor<r['offset']:
    chunk=src.read(min(1<<20,r['offset']-cursor));assert chunk
    dest.write(chunk);cursor+=len(chunk);line_cursor+=chunk.count(b'\n')
   data=src.read(r['end_offset']-r['offset']);cursor=r['end_offset']
   assert hashlib.sha256(data).hexdigest()==r['original_sha256']
   original=data.decode();old=olds[str(r['c'])];new=news[str(r['c'])]
   replacement=make(original,r,new)
   assert verify(original,old,r)==verify(replacement,new,r)
   rec=dict(id=index,c=r['c'],old_start=r['start'],old_end=r['end'],
    new_start=line_cursor+1,new_end=line_cursor+replacement.count('\n'),
    old_sha256=r['original_sha256'],new_sha256=hashlib.sha256(replacement.encode()).hexdigest(),
    old_T=len(old),new_T=len(new),exact_local_proof='all input affine frames and every rank-one term certified; tensor identity on 576 basis pairs')
   receipts.append(rec);dest.write(replacement.encode());line_cursor=rec['new_end']
   if index%40==0:print('CERTIFIED',index,flush=True)
  while chunk:=src.read(1<<20):dest.write(chunk);line_cursor+=chunk.count(b'\n')
 manifest=dict(source='bundle/dqi_best/dqi.kmb',source_sha256=source_hash,sites=receipts,
  delta_T=sum(r['new_T']-r['old_T'] for r in receipts),extra_qubits=0,
  new_kmx_lines=line_cursor,proof_status='EXACT_ALL_INPUT_AFFINE_FRAME_AND_BILINEAR_TENSOR_EQUIVALENCE')
 (args.work/'splice_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 assert manifest['delta_T']==-854
 c=km.Circuit.from_file(patched);c.to_file(args.out,format='kmb')
 out_hash=hashlib.file_digest(args.out.open('rb'),'sha256').hexdigest()
 stat=c.operation_statistics()
 result=dict(sha256=out_hash,Q=c.num_qubits,statistics=str(stat),size=args.out.stat().st_size,seconds=time.time()-start)
 if (HERE/'build.json').exists():
  expected=json.loads((HERE/'build.json').read_text())['sha256']
  assert out_hash==expected,(out_hash,expected)
  result['status']='BYTE_EXACT_REBUILD'
 (args.work/'build.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
