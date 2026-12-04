# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact bounded cofactor synthesis for an extra slope-owner retirement."""
from pathlib import Path
import argparse,json,random,time
from loader64 import cb,serialize,NOTICE

def funcs(rows,n):return [sum(row[i]<<r for r,row in enumerate(rows))for i in range(n)]
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--tt',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--tries',type=int,default=64);a=ap.parse_args();tt=json.loads(a.tt.read_text());n=len(tt['inputs']);rows=tt['rows'];best=None;start=time.monotonic()
 for split in range(1,1<<n):
  for invert in (0,1):
   left=[r for r in rows if (sum(r[i] for i in cb.bits(split))%2)==invert];right=[r for r in rows if (sum(r[i] for i in cb.bits(split))%2)!=invert]
   fs=funcs(left,n);book=cb.Codebook(fs,len(left));wanted=sum(r[-1]<<j for j,r in enumerate(left));otherfs=funcs(right,n);otherbook=cb.Codebook(otherfs,len(right));target=sum(r[-1]<<j for j,r in enumerate(right))
   if book.span.solve(wanted)is None:continue
   for seed in range(a.tries):
    p=book.represent(wanted,trials=4,seed=seed)
    if p is None:continue
    # Perturb the quadratic nullspace to explore off-care completions.
    if seed:
     expr=book.span.solve(wanted);rng=random.Random(seed+1000*split)
     for rel in book.span.nullspace:
      if rng.getrandbits(1):expr^=rel
     p=book.decode_expression(expr)
     p=book.improve_preserving_kernel(p,rounds=8,subspace_bits=5,seed=seed)
    off=p.evaluate_factored_functions(otherfs,(1<<len(right))-1);wantdiff=off^target
    q=otherbook.represent(wantdiff,trials=16,seed=seed)
    if q is None:continue
    q=otherbook.improve_preserving_kernel(q,rounds=8,subspace_bits=5,seed=seed)
    count=p.and_count+q.and_count+1
    if best is None or count<best['Toffolis']:
     names=tt['inputs']
     for row in rows:
      rr=row[:-1];packed=sum(x<<i for i,x in enumerate(rr));got=p.evaluate_bits(packed)^(((sum(row[i]for i in cb.bits(split))%2)^invert)&q.evaluate_bits(packed));assert got==row[-1]
     best=dict(notice=NOTICE,status='EXACT75_CARE_SLOPE3_COFACTOR_CERTIFICATE_NOT_NATIVE',inputs=tt['inputs'],split_mask=split,split_invert=invert,cofactor_inputs=names,base_plan=serialize(p),difference_plan=serialize(q),Toffolis=count,seed=seed,rows_checked=len(rows),seconds=time.monotonic()-start)
     a.out.write_text(json.dumps(best,indent=2)+'\n');print('BEST',count,split,invert,seed,flush=True)
 print('DONE',None if best is None else best['Toffolis'],flush=True)
if __name__=='__main__':main()
