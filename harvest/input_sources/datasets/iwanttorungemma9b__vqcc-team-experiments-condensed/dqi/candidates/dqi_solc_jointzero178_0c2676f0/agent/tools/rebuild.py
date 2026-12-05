"""Rebuild the joint-zero178 splice from the hash-pinned team-best KMB.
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
new=[tuple(v)for v in json.loads((HERE/'proofs/joint_zero178.json').read_text())['terms']]
old=[tuple(map(int,s.split()))for s in (HERE/'proofs/joint_0.txt').read_text().splitlines()[1:]]
sites=json.loads((HERE/'proofs/joint178_site_proofs.json').read_text())['sites']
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


def main():
 parser=argparse.ArgumentParser();parser.add_argument('--base',type=Path,required=True);parser.add_argument('--out',type=Path,required=True);parser.add_argument('--work',type=Path,required=True);args=parser.parse_args()
 assert not args.out.exists()and not args.work.exists();args.work.mkdir(parents=True)
 h=hashlib.file_digest(args.base.open('rb'),'sha256').hexdigest();assert h=='e8b717389cb9b7c0bf61751ae0791aee436f5759e7aaf32cce6fa354c43a1290',h
 base=args.work/'base.kmx';patched=args.work/'patched.kmx';c=km.Circuit.from_file(args.base);c.to_file(base,format='kmx');del c
 cursor=0
 with base.open('rb')as src,patched.open('wb')as dest:
  for r in sites:
   while cursor<r['offset']:
    chunk=src.read(min(1<<20,r['offset']-cursor));assert chunk;dest.write(chunk);cursor+=len(chunk)
   data=src.read(r['end_offset']-r['offset']);cursor=r['end_offset'];assert hashlib.sha256(data).hexdigest()==r['original_sha256']
   original=data.decode();replacement=make(original,r);assert verify(original,old,r)==verify(replacement,new,r);dest.write(replacement.encode())
  while chunk:=src.read(1<<20):dest.write(chunk)
 c=km.Circuit.from_file(patched);c.to_file(args.out,format='kmb');out_hash=hashlib.file_digest(args.out.open('rb'),'sha256').hexdigest()
 expected=json.loads((HERE/'build.json').read_text())['sha256'];assert out_hash==expected,(out_hash,expected)
 print(json.dumps(dict(status='BYTE_EXACT_REBUILD',sha256=out_hash,Q=c.num_qubits,statistics=str(c.operation_statistics()))))
if __name__=='__main__':main()
